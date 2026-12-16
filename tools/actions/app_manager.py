# Copyright 2021 Erfan Abdi
# Copyright 2025 Bardia Moshiri
# SPDX-License-Identifier: GPL-3.0-or-later

import logging
import os
import shutil
import time
import subprocess
import tools.config
import tools.helpers.props
import tools.helpers.ipc
from tools.interfaces import IPlatform
import dbus


# Waydroid's images read waydroid.active_apps and persist.waydroid.multi_windows; FuriLabs'
# Andromeda images their andromeda.* copies. Write both, read either.
def setActiveApps(platformService, value):
    platformService.setprop("andromeda.active_apps", value)
    platformService.setprop("waydroid.active_apps", value)

def getMultiWindows(platformService):
    value = platformService.getprop("persist.andromeda.multi_windows", "")
    if value == "":
        value = platformService.getprop("persist.waydroid.multi_windows", "false")
    return value

def install(args):
    try:
        tools.helpers.ipc.DBusSessionService()

        cm = tools.helpers.ipc.DBusContainerService()
        session = cm.GetSession()
        if session["state"] == "FROZEN":
            cm.Unfreeze()

        tmp_dir = tools.config.session_defaults["andromeda_data"] + "/waydroid_tmp"
        if not os.path.exists(tmp_dir):
            os.makedirs(tmp_dir)

        shutil.copyfile(args.PACKAGE, tmp_dir + "/base.apk")
        platformService = IPlatform.get_service(args)
        if platformService:
            platformService.installApp("/data/waydroid_tmp/base.apk")
        else:
            logging.error("Failed to access IPlatform service")
        os.remove(tmp_dir + "/base.apk")

        if session["state"] == "FROZEN":
            cm.Freeze()
    except (dbus.DBusException, KeyError):
        logging.error("Andromeda session is stopped")

def remove(args):
    try:
        tools.helpers.ipc.DBusSessionService()

        cm = tools.helpers.ipc.DBusContainerService()
        session = cm.GetSession()
        if session["state"] == "FROZEN":
            cm.Unfreeze()

        platformService = IPlatform.get_service(args)
        if platformService:
            ret = platformService.removeApp(args.PACKAGE)
            if ret != 0:
                logging.error("Failed to uninstall package: {} using IPlatform, falling back to container manager".format(args.PACKAGE))
                cm.RemoveApp(args.PACKAGE)
        else:
            logging.error("Failed to access IPlatform service")

        if session["state"] == "FROZEN":
            cm.Freeze()
    except dbus.DBusException:
        logging.error("Andromeda session is stopped")

def maybeLaunchLater(args, launchNow):
    try:
        tools.helpers.ipc.DBusSessionService()
        try:
            tools.helpers.ipc.DBusContainerService().Unfreeze()
        except:
            logging.error("Failed to unfreeze container. Trying to launch anyways...")
        launchNow()
    except dbus.DBusException:
        if startSessionUnit():
            if waitForUnlock(SESSION_START_TIMEOUT_SEC):
                launchNow()
            else:
                logging.error("Android did not come up in {} s".format(SESSION_START_TIMEOUT_SEC))
                notify("Android did not start", "Try again, or see 'andromeda log'.")
        elif shutil.which("dex") is not None and os.path.exists("/usr/share/applications/gnome-andromeda-panel.desktop"):
            subprocess.run(["dex", "/usr/share/applications/gnome-andromeda-panel.desktop"], stdout=subprocess.PIPE)
        else:
            logging.error("Starting andromeda session")
            tools.actions.session_manager.start(args, launchNow, background=False)

SESSION_UNIT = "andromeda-session.service"
SESSION_START_TIMEOUT_SEC = 180

def notify(summary, body):
    try:
        bus = dbus.SessionBus()
        notifications = dbus.Interface(
            bus.get_object("org.freedesktop.Notifications", "/org/freedesktop/Notifications"),
            "org.freedesktop.Notifications")
        notifications.Notify("Android", 0, "andromeda", summary, body, [],
                             {"urgency": dbus.Byte(0)}, 5000)
    except dbus.DBusException as e:
        logging.debug("No notification: {}".format(e))

# Android runs in the systemd user unit, so that the session is the unit's and not the
# launching app's (an app's scope is frozen while the screen is off). Start the unit when
# there is one, and wait for Android's user to be unlocked before launching.
def startSessionUnit():
    if shutil.which("systemctl") is None:
        return False
    loaded = subprocess.run(["systemctl", "--user", "show", "-P", "LoadState", SESSION_UNIT],
                            capture_output=True, text=True, check=False)
    if loaded.stdout.strip() != "loaded":
        return False
    logging.info("Starting {}".format(SESSION_UNIT))
    notify("Starting Android", "The app opens once Android is up.")
    started = subprocess.run(["systemctl", "--user", "start", "--no-block", SESSION_UNIT],
                             check=False)
    return started.returncode == 0

def sessionUnitState():
    state = subprocess.run(["systemctl", "--user", "is-active", SESSION_UNIT],
                           capture_output=True, text=True, check=False)
    return state.stdout.strip()

def waitForUnlock(timeout):
    deadline = time.monotonic() + timeout
    started = False
    while time.monotonic() < deadline:
        # The unit ended (failed, or the session gave up): Android is not coming. Right
        # after the start request it can still be inactive, before its job runs.
        state = sessionUnitState()
        if state in ("activating", "active"):
            started = True
        elif state == "failed" or (started and state == "inactive"):
            return False
        try:
            tools.helpers.ipc.DBusSessionService().Ping()
            if tools.helpers.ipc.DBusContainerService().Getprop("furios.android.userunlocked") == "true":
                return True
        except dbus.DBusException:
            pass
        time.sleep(1)
    return False

def launch(args):
    def justLaunch():
        platformService = IPlatform.get_service(args)
        if platformService:
            setActiveApps(platformService, args.PACKAGE)
            ret = platformService.launchApp(args.PACKAGE)
            multiwin = getMultiWindows(platformService)
            if multiwin == "false":
                platformService.settingsPutString(
                    2, "policy_control", "immersive.status=*")
            else:
                platformService.settingsPutString(
                    2, "policy_control", "immersive.full=*")
        else:
            logging.error("Failed to access IPlatform service")
    maybeLaunchLater(args, justLaunch)

def list(args):
    try:
        tools.helpers.ipc.DBusSessionService()

        cm = tools.helpers.ipc.DBusContainerService()
        session = cm.GetSession()
        if session["state"] == "FROZEN":
            cm.Unfreeze()

        platformService = IPlatform.get_service(args)
        if platformService:
            appsList = platformService.getAppsInfo()
            for app in appsList:
                print("Name: " + app["name"])
                print("packageName: " + app["packageName"])
                print("versionName: " + app["versionName"])
                print("categories:")
                for cat in app["categories"]:
                    print("\t" + cat)
        else:
            logging.error("Failed to access IPlatform service")

        if session["state"] == "FROZEN":
            cm.Freeze()
    except dbus.DBusException:
        logging.error("Andromeda session is stopped")

def showFullUI(args):
    def justShow():
        platformService = IPlatform.get_service(args)
        if platformService:
            setActiveApps(platformService, "Andromeda")
            platformService.settingsPutString(2, "policy_control", "null*")
        else:
            logging.error("Failed to access IPlatform service")
    maybeLaunchLater(args, justShow)

def intent(args):
    def justLaunch():
        platformService = IPlatform.get_service(args)
        if platformService:
            ret = platformService.launchIntent(args.ACTION, args.URI)
            if ret == "":
                return
            pkg = ret if ret != "android" else "Andromeda"
            setActiveApps(platformService, pkg)
            multiwin = getMultiWindows(platformService)
            if multiwin == "false":
                platformService.settingsPutString(
                    2, "policy_control", "immersive.status=*")
            else:
                platformService.settingsPutString(
                    2, "policy_control", "immersive.full=*")
        else:
            logging.error("Failed to access IPlatform service")
    maybeLaunchLater(args, justLaunch)
