#!/bin/bash
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
mount -t tmpfs -o size=1m tmp /tmp
exec 2>&1
echo "== error flag"
B=/tmp/z; mkdir -p $B/0
echo "add id=0,capacity_mb=16,zone_size_mb=4,conv_zones=0,base_dir=$B" > /dev/zloop-control || echo "RESULT setup FAIL"
dd if=/dev/zero of=/dev/zloop0 bs=2M count=1 oflag=direct conv=notrunc status=none && echo "RESULT write should have failed"
truncate -s 5000 $B/0/seq-000000
for i in 1 2 3; do blkzone report -c 1 /dev/zloop0 && echo "RESULT report $i accepted" || echo "RESULT report $i refused"; done
truncate -s 8192 $B/0/seq-000000
blkzone report -c 1 /dev/zloop0 && echo "RESULT after repair accepted"
dd if=/dev/zero of=/dev/zloop0 bs=2M count=1 seek=2 oflag=direct conv=notrunc status=none && echo "RESULT write should have failed"
blkzone finish -o 8192 -l 8192 /dev/zloop0 && echo "RESULT finish after a failed write: $(stat -c %s $B/0/seq-000001) (expected 4194304)"
blkzone report -o 8192 -c 1 /dev/zloop0
echo "RESULT kernel log: $(dmesg | grep -ciE "BUG|WARNING:|KASAN|possible (recursive|circular)|INFO:|corrupt|inconsistent|stall|hung") warnings"
dmesg | grep -iE "BUG|WARNING:|KASAN|possible (recursive|circular)|INFO:|corrupt|inconsistent|stall|hung" | head -20
echo "== end"
