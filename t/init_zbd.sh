#!/bin/bash
export PATH=/usr/bin:/bin:/usr/sbin:/sbin HOME=/tmp H=${0%/*};
mount -t tmpfs -o size=700m tmp /tmp; mount -t configfs c /sys/kernel/config; mount -t debugfs d /sys/kernel/debug; true
exec 2>&1
echo "== blktests"
mkdir -p /tmp/z/7
echo "add id=7,capacity_mb=512,zone_size_mb=4,conv_zones=4,base_dir=/tmp/z,buffered_io,max_open_zones=8" > /dev/zloop-control
cd $H/../blktests && TIMEOUT=10 TEST_DEVS=/dev/zloop7 ./check -o /tmp/results zbd/002 zbd/003 zbd/004 zbd/005 zbd/006 zbd/015 2>&1 | sed 's/\x1b[^mA]*[mA]//g' | grep -vE "^    (runtime|state)" | head -60
dmesg | grep -E "BUG|WARNING|KASAN|possible" | sort | uniq -c | head
echo "RESULT kernel log: $(dmesg | grep -ciE "BUG|WARNING:|KASAN|possible (recursive|circular)|INFO:|corrupt|inconsistent|stall|hung") warnings"
dmesg | grep -iE "BUG|WARNING:|KASAN|possible (recursive|circular)|INFO:|corrupt|inconsistent|stall|hung" | head -20
echo "== end"
