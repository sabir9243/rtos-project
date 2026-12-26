#ifndef __DEVICE_H__
#define __DEVICE_H__

typedef struct device {
    char *name;
    void *data;
    void *config;
};

#endif // __DEVICE_H__