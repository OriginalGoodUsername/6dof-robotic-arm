/*
  I2C Scanner - checks whether the Arduino can see the PCA9685.

  Wiring (Arduino Uno):
    PCA9685 SDA -> A4
    PCA9685 SCL -> A5
    PCA9685 VCC -> 5V   (chip logic power - green LED should light)
    PCA9685 GND -> GND  (shared with everything else)

  Open Serial Monitor at 115200.
  A healthy PCA9685 shows up at address 0x40.
*/

#include <Wire.h>

void setup() {
  Wire.begin();
  Serial.begin(115200);
  while (!Serial) {}
  Serial.println("\nI2C Scanner ready.");
}

void loop() {
  byte count = 0;

  Serial.println("Scanning...");

  for (byte addr = 1; addr < 127; addr++) {
    Wire.beginTransmission(addr);
    byte error = Wire.endTransmission();

    if (error == 0) {
      Serial.print("  Device found at 0x");
      if (addr < 16) Serial.print("0");
      Serial.print(addr, HEX);
      if (addr == 0x40) Serial.print("   <- PCA9685 (default address)");
      Serial.println();
      count++;
    }
  }

  if (count == 0) {
    Serial.println("  No I2C devices found.");
    Serial.println("  -> Check: VCC to 5V, GND common, SDA=A4, SCL=A5, wiring seated.");
  } else {
    Serial.print("  Done. ");
    Serial.print(count);
    Serial.println(" device(s) found.");
  }

  Serial.println();
  delay(3000);
}
