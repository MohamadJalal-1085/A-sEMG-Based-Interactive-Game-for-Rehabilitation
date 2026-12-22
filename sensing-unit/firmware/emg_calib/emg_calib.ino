// emg_calib.ino - sEMG on GPIO34, sampled at 3000 Hz.
// Results go out as text lines over Bluetooth Serial (to Unity) and over USB serial (for debugging).
// Needs a classic ESP32 (ESP32-WROOM / DevKit). ESP32-S2/S3/C3 have no Bluetooth Serial.
#include <BluetoothSerial.h>
#include "coeffs.h"
#include "pipe.h"
#include "calib.h"

const int ADC_PIN = 34;
const char *BT_NAME = "EMG-Sensor";     // the name you pair with in Windows Bluetooth settings

BluetoothSerial SerialBT;
App app;
uint32_t nextTime;
uint8_t ph = 0;

// the one place output goes: one write per line to each link
void emit(const char *line) {
  char b[64];
  int n = snprintf(b, sizeof b, "%s\n", line);
  if (n <= 0) return;
  if (n >= (int)sizeof b) n = sizeof b - 1;
  Serial.write((const uint8_t *)b, n);
  if (SerialBT.hasClient()) SerialBT.write((const uint8_t *)b, n);   // no client: skip, never wait
}

// commands: one word per line (CAL, STATUS), any case. Each link has its own buffer.
struct CmdReader {
  char buf[16];
  uint8_t len = 0;
  void poll(Stream &s) {
    while (s.available()) {
      char c = s.read();
      if (c == '\n' || c == '\r') {
        if (len) { buf[len] = 0; app.command(buf); len = 0; }
      } else if (len < sizeof buf - 1) {
        buf[len++] = toupper(c);
      }
    }
  }
};
CmdReader usbCmd, btCmd;

void setup() {
  Serial.begin(921600);
  analogReadResolution(12);
  analogSetPinAttenuation(ADC_PIN, ADC_11db);
  SerialBT.begin(BT_NAME);
  delay(500);
  Serial.println();                     // end any boot-noise line
  emit("S BOOT");
  nextTime = micros() + 1000;
}

void loop() {
  while ((int32_t)(micros() - nextTime) < 0) { }
  float v = analogRead(ADC_PIN);
  nextTime += (ph == 2) ? 334 : 333;    // 3000 Hz
  ph = (ph + 1) % 3;
  app.feed(v);
  usbCmd.poll(Serial);
  btCmd.poll(SerialBT);
}
