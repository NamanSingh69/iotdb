#!/bin/bash
# First program of the throwaway test machine: $1 is the test script.
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t tmpfs run /run
[ -e /dev/fd ] || ln -s /proc/self/fd /dev/fd
exec </dev/null >/dev/console 2>&1
[ "$LOUD" ] || dmesg -n 1
bash "$1"
echo "== exit $?"
sync; echo o > /proc/sysrq-trigger; while :; do :; done
