/*
  Standalone servo test - no Python/serial needed.
  Drives the PCA9685 directly for a bench movement check.

  Sequence:
    1. Centers all 6 servos to 90 degrees at startup (2 sec)
    2. Repeats a sweep on all 6 servos: 90 -> 135 -> 45 -> 90

  Wiring:
    PCA9685 SDA -> A4, SCL -> A5, VCC -> 5V, GND -> common ground
    PCA9685 V+  -> 6V from buck converter (SERVO POWER)
    Servos plugged into channels 0-5

  Open Serial Monitor at 115200 to see what it's doing.
*/

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pca9685 = Adafruit_PWMServoDriver();

#define SERVOMIN  100
#define SERVOMAX  500
#define NUM_SERVOS 6

int toPulse(int angle) {
  return map(angle, 0, 180, SERVOMIN, SERVOMAX);
}

void setAll(int angle) {
  int pulse = toPulse(angle);
  for (int ch = 0; ch < NUM_SERVOS; ch++) {
    pca9685.setPWM(ch, 0, pulse);
  }
}

void setup() {
  Serial.begin(115200);
  pca9685.begin();
  pca9685.setPWMFreq(50);
  Serial.println("Servo test starting...");

  Serial.println("Centering all servos to 90...");
  setAll(90);
  delay(2000);
}

void loop() {
  Serial.println("Sweep up: 90 -> 135");
  for (int a = 90; a <= 135; a++) { setAll(a); delay(15); }
  delay(500);

  Serial.println("Sweep down: 135 -> 45");
  for (int a = 135; a >= 45; a--) { setAll(a); delay(15); }
  delay(500);

  Serial.println("Back to center: 45 -> 90");
  for (int a = 45; a <= 90; a++) { setAll(a); delay(15); }
  delay(1000);
}
