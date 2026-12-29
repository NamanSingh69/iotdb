// Flush the write cache of a block device.
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>
int main(int c,char**v){int fd=open(v[1],O_RDWR); if(fd<0||fsync(fd)){perror("RESULT flush FAIL");return 1;} return 0;}
