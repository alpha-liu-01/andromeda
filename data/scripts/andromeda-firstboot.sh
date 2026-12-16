#!/bin/sh
# Andromeda's first initialisation, at the first boot of an image that has it installed (the
# package's postinst skips it in a chroot). On a Halium host, init reads the host's props and
# checks for its graphics allocator to pick the host's gralloc; before the host's Android
# services are up it would fall back to SwiftShader. So wait for the allocator first (HIDL on
# /dev/hwbinder, or AIDL on /dev/binder), at most three minutes.
if [ -e /dev/hwbinder ] && command -v binder-wait >/dev/null; then
	i=0
	while [ $i -lt 90 ]; do
		timeout 2 binder-wait -q android.hardware.graphics.allocator@4.0::IAllocator/default && break
		timeout 2 binder-wait -q -d /dev/binder android.hardware.graphics.allocator.IAllocator/default && break
		i=$((i + 1))
	done
fi
exec /usr/bin/andromeda init
