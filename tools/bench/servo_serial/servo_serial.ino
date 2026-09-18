/*
  Serial Monitor servo tester (PCA9685).
  Type a command and press Enter to move ONE servo:

    2,90     -> move channel 2 to 90 degrees
    0,180    -> move channel 0 to 180
    5,45     -> move channel 5 to 45
    all,90   -> move ALL channels 0-5 to 90
    sweep,3  -> sweep channel 3 from 0->180->90

  Spaces are ok:  "2, 90" works too.

  Open Serial Monitor at 115200, line ending = "Newline".

  Wiring: PCA9685 SDA->A4, SCL->A5, VCC->5V, GND->common,
          V+ -> 6V from buck, servos on channels 0-5.
*/

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pca9685 = Adafruit_PWMServoDriver();

#define SERVOMIN  100
#define SERVOMAX  500

String inputString = "";

int toPulse(int angle) {
  return map(angle, 0, 180, SERVOMIN, SERVOMAX);
}

void moveServo(int ch, int angle) {
  ch = constrain(ch, 0, 15);
  angle = constrain(angle, 0, 180);
  pca9685.setPWM(ch, 0, toPulse(angle));
  Serial.print("Channel ");
  Serial.print(ch);
  Serial.print(" -> ");
  Serial.print(angle);
  Serial.println(" deg");
}

void setup() {
  Serial.begin(115200);
  pca9685.begin();
  pca9685.setPWMFreq(50);
  Serial.println("Servo serial tester ready.");
  Serial.println("Type:  channel,angle   e.g.  2,90");
  Serial.println("       all,90   or   sweep,3");
}

void loop() {
  if (!Serial.available()) return;

  inputString = Serial.readStringUntil('\n');
  inputString.trim();
  if (inputString.length() == 0) return;

  int commaIndex = inputString.indexOf(',');
  if (commaIndex < 0) {
    Serial.println("Bad format. Use: channel,angle  (e.g. 2,90)");
    return;
  }

  String left  = inputString.substring(0, commaIndex);
  String right = inputString.substring(commaIndex + 1);
  left.trim();
  right.trim();

  // all,ANGLE
  if (left == "all") {
    int angle = right.toInt();
    for (int ch = 0; ch < 6; ch++) moveServo(ch, angle);
    return;
  }

  // sweep,CHANNEL
  if (left == "sweep") {
    int ch = right.toInt();
    Serial.print("Sweeping channel ");
    Serial.println(ch);
    for (int a = 0;   a <= 180; a += 5) { moveServo(ch, a); delay(30); }
    for (int a = 180; a >= 0;   a -= 5) { moveServo(ch, a); delay(30); }
    moveServo(ch, 90);
    return;
  }

  // channel,angle
  int ch    = left.toInt();
  int angle = right.toInt();
  moveServo(ch, angle);
}
