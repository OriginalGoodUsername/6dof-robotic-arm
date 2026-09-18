/*
  Interactive stepper control via Serial Monitor (A4988 + NEMA 17).

  Wiring:
    A4988 STEP -> D3    DIR -> D4
    VDD -> 5V   GND -> Arduino GND (shared with LiPo GND)
    VMOT -> 11.1V LiPo (+)   100uF cap across VMOT/GND
    RESET + SLEEP jumpered together
    Coil A -> 1A,1B    Coil B -> 2A,2B

  Open Serial Monitor at 115200, set line ending to "Newline".

  Commands (type and press Enter):
    200      -> move 200 steps forward  (one full rev, no microstepping)
    -200     -> move 200 steps backward
    50       -> nudge 50 steps forward
    d1500    -> set step delay to 1500 us (bigger = slower). e.g. d800 = faster
    ?        -> print current settings
*/

#define STEP_PIN   3
#define DIR_PIN    4

int stepDelay = 1500;   // microseconds between pulses (start slow & safe)

String inputString = "";

void setup() {
  Serial.begin(115200);
  pinMode(STEP_PIN, OUTPUT);
  pinMode(DIR_PIN, OUTPUT);
  digitalWrite(STEP_PIN, LOW);
  digitalWrite(DIR_PIN, LOW);

  Serial.println("Stepper serial control ready.");
  Serial.println("Type a number of steps (e.g. 200 or -200) and press Enter.");
  Serial.println("Type dNNN to set speed (e.g. d1500). Type ? for status.");
}

void moveSteps(long steps) {
  digitalWrite(DIR_PIN, steps > 0 ? HIGH : LOW);
  long n = steps > 0 ? steps : -steps;

  Serial.print("Moving ");
  Serial.print(steps);
  Serial.println(" steps...");

  for (long i = 0; i < n; i++) {
    digitalWrite(STEP_PIN, HIGH);
    delayMicroseconds(stepDelay);
    digitalWrite(STEP_PIN, LOW);
    delayMicroseconds(stepDelay);
  }
  Serial.println("Done.");
}

void printStatus() {
  Serial.print("Step delay: ");
  Serial.print(stepDelay);
  Serial.println(" us");
}

void loop() {
  if (Serial.available()) {
    inputString = Serial.readStringUntil('\n');
    inputString.trim();
    if (inputString.length() == 0) return;

    if (inputString == "?") {
      printStatus();
    }
    else if (inputString.charAt(0) == 'd') {
      int v = inputString.substring(1).toInt();
      if (v >= 100) {
        stepDelay = v;
        Serial.print("Step delay set to ");
        Serial.println(stepDelay);
      } else {
        Serial.println("Delay too low, min 100.");
      }
    }
    else {
      long steps = inputString.toInt();
      if (steps != 0) moveSteps(steps);
      else Serial.println("Enter a nonzero number, or dNNN, or ?");
    }
  }
}
