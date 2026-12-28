/* the Pico SDK, as much as src/rp2350/keyboard.c uses (tests/boardkeys.c): its clock is the test's */
#ifndef rinc_TEST_PICO_STDLIB_H
#define rinc_TEST_PICO_STDLIB_H
#include <stdint.h>
static uint64_t rinc_testNow; /* (microseconds) */
static inline uint64_t time_us_64(void) { return rinc_testNow; }
#define GPIO_OUT 1
static inline void gpio_init(int pin) { (void)pin; }
static inline void gpio_set_dir(int pin, int out) { (void)pin; (void)out; }
static inline void gpio_put(int pin, int on) { (void)pin; (void)on; }
static inline void *alarm_pool_get_default(void) { return 0; }
#endif
