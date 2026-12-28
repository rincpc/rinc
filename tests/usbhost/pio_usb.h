/* PIO-USB's configuration, as src/rp2350/keyboard.c sets it (tests/boardkeys.c) */
#ifndef rinc_TEST_PIO_USB_H
#define rinc_TEST_PIO_USB_H
typedef struct { int pin_dp, tx_ch; void *alarm_pool; } pio_usb_configuration_t;
#define PIO_USB_DEFAULT_CONFIG {0, 0, 0}
#endif
