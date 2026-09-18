/*
  A4988 stepper bench test.
  Sends steps for three revolutions in each direction, with a pause between.

  MICROSTEP must match MS1/MS2/MS3 wiring to keep the commanded turn count
  consistent with the driver's microstep setting.

     MS pins wiring            -> set MICROSTEP to
     ALL DISCONNECTED (full)   -> 1
     MS1=5V                    -> 2
     MS2=5V                    -> 4
     MS1+MS2=5V                -> 8
     MS1+MS2+MS3=5V            -> 16

  For full steps, disconnect MS1/MS2/MS3 and leave MICROSTEP = 1.
*/

#define STEP_PIN   3
#define DIR_PIN    4

#define MICROSTEP           1     // <-- MUST match MS pin wiring (1 = full step)
#define FULL_STEPS_PER_REV  200   // 1.8-degree motor
#define STEPS_PER_REV       (FULL_STEPS_PER_REV * MICROSTEP)

#define STEP_INTERVAL 1500   // microseconds between edges. Full-step: 1000-2000.
                             // If you raise MICROSTEP, LOWER this (e.g. 16 -> ~150).

void stepMotor(bool dir, long steps) {
  digitalWrite(DIR_PIN, dir);
  delayMicroseconds(5);              // let DIR settle before stepping
  for (long i = 0; i < steps; i++) {
    digitalWrite(STEP_PIN, HIGH);
    delayMicroseconds(STEP_INTERVAL);
    digitalWrite(STEP_PIN, LOW);
    delayMicroseconds(STEP_INTERVAL);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(STEP_PIN, OUTPUT);
  pinMode(DIR_PIN, OUTPUT);
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(DIR_PIN, LOW);
  Serial.print("Diagnostic start. MICROSTEP=");
  Serial.print(MICROSTEP);
  Serial.print("  STEPS_PER_REV=");
  Serial.println(STEPS_PER_REV);
}

void loop() {
  Serial.println("Spinning 3 revolutions CLOCKWISE...");
  stepMotor(HIGH, (long)STEPS_PER_REV * 3);
  delay(800);

  Serial.println("Spinning 3 revolutions COUNTER-CLOCKWISE...");
  stepMotor(LOW, (long)STEPS_PER_REV * 3);
  delay(800);
}
