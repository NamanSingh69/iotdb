// Stress zloop open zone accounting: each thread owns one zone.
#define _GNU_SOURCE
#include <fcntl.h>
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/blkzoned.h>
#define ZSECT 8192ULL
static int fd, secs, nz;
static long rounds[64], eio[64];
static int zop(unsigned long op, int z){struct blk_zone_range r={z*ZSECT,ZSECT};return ioctl(fd,op,&r);}
static void *w(void *a){
	int z=(long)a; void *b; unsigned s=z+1; time_t end=time(0)+secs;
	posix_memalign(&b,4096,4096); memset(b,z,4096); zop(BLKRESETZONE,z);
	while(time(0)<end){
		if(pwrite(fd,b,4096,z*ZSECT*512)<0) eio[z]++;
		if(rand_r(&s)&1) zop(BLKCLOSEZONE,z);
		zop(BLKRESETZONE,z); rounds[z]++;
	}
	return 0;
}
int main(int c,char**v){
	pthread_t t[64]; long r=0,e=0; int ok=0;
	fd=open(v[1],O_RDWR|O_DIRECT); nz=atoi(v[2]); secs=atoi(v[3]); int max=atoi(v[4]);
	if(fd<0){perror("open");return 1;}
	for(long i=0;i<nz;i++)pthread_create(&t[i],0,w,(void*)i);
	for(int i=0;i<nz;i++){pthread_join(t[i],0);r+=rounds[i];e+=eio[i];}
	for(int i=0;i<nz;i++)zop(BLKRESETZONE,i);
	for(int i=0;i<nz;i++)if(!zop(BLKOPENZONE,i))ok++;
	printf("RESULT rounds %ld, failed writes %ld, explicit opens %d expected %d %s\n",r,e,ok,max,ok==max?"PASS":"FAIL");
	for(int i=0;i<nz;i++)zop(BLKRESETZONE,i);
	return 0;
}
