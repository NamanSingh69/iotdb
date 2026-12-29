#!/bin/bash
# Runs only as init of a throwaway user mode Linux guest. /tmp/img is a file on the guest's own tmpfs.
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
mount -t tmpfs -o size=500m tmp /tmp
exec 2>&1
echo "== cache"; C=/dev/zloop-control
truncate -s 200M /tmp/img; mkfs.ext4 -q -F /tmp/img; mkdir -p /tmp/ext /tmp/a /tmp/b; mount -o loop /tmp/img /tmp/ext
sz() { stat -c %s $B/0/seq-00000$1; }
wr() { dd if=/dev/zero of=/dev/zloop0 bs=64K count=$2 seek=$(($1*64+$3)) oflag=direct conv=notrunc status=none; }
chk() { [ $2 = $3 ] && r=PASS || r=FAIL; echo "RESULT $N: $1: $2 (expected $3) $r"; }
add() { echo "add id=0,capacity_mb=32,zone_size_mb=4,conv_zones=0,base_dir=$B,discard_write_cache$O" > $C || echo "add failed"; }
z() { blkzone $1 -o $(($2*8192)) -l 8192 /dev/zloop0; }
for c in "/tmp/a|,buffered_io" "/tmp/b|" "/tmp/ext|"; do
	B=${c%|*}; O=${c#*|}; N="$B$O"; mkdir -p $B/0
	add
	wr 0 1 0; wr 6 1 0; wr 7 1 0; ${0%/*}/fl /dev/zloop0
	wr 0 1 1; wr 1 1 0; wr 2 64 0
	wr 3 1 0; z finish 3; z finish 4; wr 5 64 0; z finish 5
	z reset 6; wr 6 2 0; z finish 7; z reset 7
	echo "remove id=0" > $C
	chk "flushed, then one more write" $(sz 0) 65536; chk "written, not flushed" $(sz 1) 0; chk "written until full, not flushed" $(sz 2) 0
	chk "written, finished" $(sz 3) 4194304; chk "empty, finished" $(sz 4) 4194304; chk "full, finished" $(sz 5) 4194304
	chk "flushed, reset, written" $(sz 6) 0; chk "flushed, finished, reset" $(sz 7) 0
	add; blkzone report /dev/zloop0 | sed 's/.*zcond: *\([0-9]*\)(\(..\)).*/\2/' | tr '\n' ' '; echo; echo "remove id=0" > $C
done
dmesg | grep -E "BUG|WARNING|KASAN|possible|failed to trunc" | sort | uniq -c | head
echo "RESULT kernel log: $(dmesg | grep -ciE "BUG|WARNING:|KASAN|possible (recursive|circular)|INFO:|corrupt|inconsistent|stall|hung") warnings"
dmesg | grep -iE "BUG|WARNING:|KASAN|possible (recursive|circular)|INFO:|corrupt|inconsistent|stall|hung" | head -20
echo "== end"
