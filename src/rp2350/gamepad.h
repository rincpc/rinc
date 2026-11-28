/* Xbox controllers (gamepad.c): player 1's buttons (as rinc_buttons' bits) and Xbox button, read with
   rinc_padRead; rinc_axes too */
#ifndef rinc_GAMEPAD_H
#define rinc_GAMEPAD_H
#include <stdint.h>
extern uint16_t rinc_padButtons;
extern uint8_t rinc_padGuide, rinc_padCount;
void rinc_padNotes(void (*note)(const char *fmt, unsigned a, unsigned b, unsigned c));
void rinc_padTask(void); /* with tuh_task */
void rinc_padRead(void); /* before a frame */
/* a HID gamepad (keyboard.c's HID interfaces): 1 if it is one, taken as a player's; its reports; gone */
int rinc_hidPadMount(uint8_t dev, uint8_t instance, const uint8_t *desc, uint16_t len, uint16_t vid, uint16_t pid);
int rinc_hidPadReport(uint8_t dev, uint8_t instance, const uint8_t *r, uint16_t len);
void rinc_hidPadGone(uint8_t dev, uint8_t instance);
#endif
