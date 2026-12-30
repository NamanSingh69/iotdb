// As many writers as open zones (or fewer), each moves to another of its zones after every few writes. No write may fail.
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
#define ZONES 8
static int fd, secs, bs, nt, max; static long w[64], e[64], hops[64];
static int zop(unsigned long op, int z){struct blk_zone_range r={z*ZSECT,ZSECT};return ioctl(fd,op,&r);}
static void *run(void *a){
	int t=(long)a, z=t; void *b; unsigned s=t+7; time_t end=time(0)+secs; off_t o[ZONES]={0};
	posix_memalign(&b,4096,bs); memset(b,t+1,bs);
	while(time(0)<end){
		int n=1+rand_r(&s)%3;
		while(n--){
			if(o[z]==ZSECT*512){zop(BLKRESETZONE,z); o[z]=0;}
			if(pwrite(fd,b,bs,z*ZSECT*512+o[z])==bs) o[z]+=bs; else e[t]++;
			w[t]++;
		}
		z+=nt; if(z>=ZONES) z=t; hops[t]++;
	}
	return 0;
}
int main(int c,char**v){
	pthread_t t[64]; long n=0,f=0,h=0; int ok=0;
	fd=open(v[1],O_RDWR|O_DIRECT); nt=atoi(v[2]); secs=atoi(v[3]); bs=atoi(v[4]); max=atoi(v[5]);
	if(fd<0){perror("open");return 1;}
	for(int i=0;i<ZONES;i++)zop(BLKRESETZONE,i);
	for(long i=0;i<nt;i++)pthread_create(&t[i],0,run,(void*)i);
	for(int i=0;i<nt;i++){pthread_join(t[i],0);n+=w[i];f+=e[i];h+=hops[i];}
	for(int i=0;i<ZONES;i++)zop(BLKRESETZONE,i);
	for(int i=0;i<ZONES;i++)if(!zop(BLKOPENZONE,i))ok++;
	for(int i=0;i<ZONES;i++)zop(BLKRESETZONE,i);
	printf("RESULT hop: %d writers, limit %d, %d bytes: writes %ld, moves %ld, failed %ld, explicit opens %d %s\n",nt,max,bs,n,h,f,ok,(!f&&ok==max)?"PASS":"FAIL");
	return 0;
}
