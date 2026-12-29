#!/bin/bash
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t tmpfs -o size=1m tmp /tmp
exec >/dev/console 2>&1
echo "== error flag"
B=/tmp/z; mkdir -p $B/0
echo "add id=0,capacity_mb=16,zone_size_mb=4,conv_zones=0,base_dir=$B" > /dev/zloop-control || echo "RESULT setup FAIL"
dd if=/dev/zero of=/dev/zloop0 bs=2M count=1 oflag=direct conv=notrunc status=none && echo "RESULT write should have failed"
truncate -s 5000 $B/0/seq-000000
for i in 1 2 3; do blkzone report -c 1 /dev/zloop0 && echo "RESULT report $i accepted" || echo "RESULT report $i refused"; done
truncate -s 8192 $B/0/seq-000000
blkzone report -c 1 /dev/zloop0 && echo "RESULT after repair accepted"
echo "== end"; echo o > /proc/sysrq-trigger; sleep 5
