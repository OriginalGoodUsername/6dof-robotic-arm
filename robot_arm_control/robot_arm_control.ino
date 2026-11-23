/*
  robot_arm_control.ino  -  firmware for the 6-DOF robotic arm (Arduino Uno)

  Listens on serial for commands from the Python scripts (gamepad_arm.py,
  arm.py, calibrate.py, control3d.py and the scripts in test/) and drives:
    - 6 servos through the PCA9685 (SDA -> A4, SCL -> A5), channels 0-5
    - the base stepper through the A4988 (STEP -> D3, DIR -> D4)

  On power-up or reset, every servo centers to 90 degrees.
  The Uno resets each time a Python script connects, so it re-centers then too.

  Serial: 115200 baud, one command per line.
  Serial Monitor: set the line ending to "Newline".

    ch,angle   move PCA9685 channel ch (0-15) to angle (0-180)   e.g.  3,120
    STEP:n     step the base n steps (negative = other way)       e.g.  STEP:-40
    ROT:d      spin the base: 1 or -1 = spin, 0 = stop            e.g.  ROT:1

  Channel numbers are the physical PCA9685 channels. The Python scripts
  already remap their servo numbers (CHANNEL_MAP) and always move both
  servos of the mirrored shoulder pair (channels 0 and 1) together.

  Needs the "Adafruit PWM Servo Driver Library" (same as servo_serial.ino).
*/

#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

// --- Servos -------------------------------------------------------------------
#define SERVO_FREQ   50     // Hz
#define SERVOMIN     100    // PCA9685 pulse count at 0 deg   (same as servo_serial.ino)
#define SERVOMAX     500    // PCA9685 pulse count at 180 deg
#define NUM_SERVOS   6      // servos on channels 0-5
#define HOME_ANGLE   90     // every servo goes here on startup

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();   // I2C address 0x40

// --- Base stepper (A4988) -----------------------------------------------------
#define STEP_PIN       3
#define DIR_PIN        4
#define STEP_DELAY_US  1500   // speed of STEP: moves (same as stepper_serial.ino). Bigger = slower.
#define ROT_DELAY_US   2000   // speed of ROT: spinning. Bigger = slower.
#define INVERT_DIR     false  // set to true if the base turns the wrong way

#define PRINT_REPLIES  true   // print a short reply to each command

long stepsLeft = 0;           // steps still to do from STEP: commands (+ or -)
int  rotDir    = 0;           // ROT: direction: -1, 0 or +1
int  dirPinSet = 0;           // direction the DIR pin is currently set for
unsigned long lastStepUs = 0;

// --- Serial input -------------------------------------------------------------
char lineBuf[32];
byte lineLen = 0;
bool lineTooLong = false;

// ------------------------------------------------------------------------------
void setServo(int ch, int angle) {
  angle = constrain(angle, 0, 180);
  pwm.setPWM(ch, 0, map(angle, 0, 180, SERVOMIN, SERVOMAX));
}

void setup() {
  Serial.begin(115200);

  pinMode(STEP_PIN, OUTPUT);
  pinMode(DIR_PIN, OUTPUT);
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(DIR_PIN, LOW);

  pwm.begin();
  pwm.setPWMFreq(SERVO_FREQ);
  delay(10);

  // Center every servo. Channels 0 and 1 are the mirrored shoulder pair, so
  // they're set back to back. The rest are spaced out to go easy on the supply.
  for (int ch = 0; ch < NUM_SERVOS; ch++) {
    setServo(ch, HOME_ANGLE);
    if (ch >= 1) delay(50);
  }

  Serial.println(F("Robot arm ready - all servos at 90."));
  Serial.println(F("Commands: ch,angle | STEP:n | ROT:1 / ROT:-1 / ROT:0"));
}

void loop() {
  readSerial();
  runStepper();
}

// --- Serial -------------------------------------------------------------------
// Collects characters into lineBuf and runs at most one command per loop()
// pass, so the stepper keeps getting its steps between commands.
void readSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;               // Serial Monitor "Both NL & CR"

    if (c == '\n') {
      lineBuf[lineLen] = '\0';
      bool tooLong = lineTooLong;
      lineLen = 0;
      lineTooLong = false;

      if (tooLong) {
        if (PRINT_REPLIES) Serial.println(F("? line too long"));
      } else {
        handleCommand(lineBuf);
      }
      return;
    }

    if (lineLen < sizeof(lineBuf) - 1) lineBuf[lineLen++] = c;
    else                               lineTooLong = true;
  }
}

void handleCommand(char *cmd) {
  while (*cmd == ' ') cmd++;
  if (*cmd == '\0') return;                // blank line

  // STEP:n  ->  add n steps to the base's queued move
  if (strncasecmp(cmd, "STEP:", 5) == 0) {
    long n = atol(cmd + 5);
    rotDir = 0;                            // a STEP move stops any spinning
    stepsLeft += n;
    if (PRINT_REPLIES) { Serial.print(F("STEP ")); Serial.println(n); }
    return;
  }

  // ROT:d  ->  spin the base until ROT:0
  if (strncasecmp(cmd, "ROT:", 4) == 0) {
    int d = atoi(cmd + 4);
    rotDir = (d > 0) ? 1 : (d < 0) ? -1 : 0;
    stepsLeft = 0;                         // drop any queued STEP move
    if (PRINT_REPLIES) { Serial.print(F("ROT ")); Serial.println(rotDir); }
    return;
  }

  // ch,angle  ->  move one servo
  char *comma = strchr(cmd, ',');
  if (comma && isdigit(cmd[0])) {
    char *a = comma + 1;
    while (*a == ' ') a++;
    long ch = atol(cmd);
    if (isdigit(*a) && ch >= 0 && ch <= 15) {
      int angle = constrain(atol(a), 0, 180);
      setServo(ch, angle);
      if (PRINT_REPLIES) {
        Serial.print(F("ch "));
        Serial.print(ch);
        Serial.print(F(" -> "));
        Serial.println(angle);
      }
      return;
    }
  }

  if (PRINT_REPLIES) Serial.println(F("? use  ch,angle  STEP:n  ROT:d"));
}

// --- Base stepper -------------------------------------------------------------
// Gives one step each time the delay has passed, so stepping never blocks the
// serial reading. Like stepper_serial.ino, there is one step every 2 x delay.
void runStepper() {
  int dir;
  unsigned long delayUs;

  if (rotDir != 0) {
    dir = rotDir;
    delayUs = ROT_DELAY_US;
  } else if (stepsLeft != 0) {
    dir = (stepsLeft > 0) ? 1 : -1;
    delayUs = STEP_DELAY_US;
  } else {
    return;                                // nothing to do
  }

  unsigned long now = micros();
  if (now - lastStepUs < 2 * delayUs) return;   // not time for the next step yet
  lastStepUs = now;

  if (dir != dirPinSet) {
    bool high = (dir > 0) != INVERT_DIR;
    digitalWrite(DIR_PIN, high ? HIGH : LOW);
    dirPinSet = dir;
    delayMicroseconds(5);                  // let DIR settle before stepping
  }

  digitalWrite(STEP_PIN, HIGH);
  delayMicroseconds(5);
  digitalWrite(STEP_PIN, LOW);

  if (rotDir == 0) stepsLeft -= dir;
}
