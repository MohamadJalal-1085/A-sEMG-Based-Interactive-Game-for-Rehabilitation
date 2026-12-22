// calib.h - calibration (rest + 3 squeezes) and the 0-100 % activation sent to Unity.
// Needs coeffs.h and pipe.h first, and emit(const char*) from the sketch.
//
// Lines sent (what Unity reads):
//   S BOOT | S CAL              starting / recalibrating, keep still
//   S REST 5                    relax for 5 s
//   S SQUEEZE n | S RELAX n     squeeze hard / relax, n = 1..3
//   S READY restTop full ratio  calibration done, 'A' lines follow
//   S STATE phase 1             answer to STATUS
//   A percent on envelope       100 per second
// Commands received: CAL, STATUS
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

void emit(const char *line);

static int cmpFloat(const void *a, const void *b) {
  float x = *(const float *)a, y = *(const float *)b;
  return (x > y) - (x < y);
}

enum Phase { P_OFFSET, P_SETTLE, P_REST, P_SQUEEZE, P_RUN };

struct App {
  static const uint32_t OFFSET_N = 3000;     // 1 s at 3000 Hz: measure the DC level
  static const uint32_t SETTLE_N = 3000;     // 1 s: let the filters settle
  static const int DECIM = 30;               // every 30th envelope value -> 100 values/s
  static const int REST_N = 500;             // 5 s of rest
  static const int REST_SKIP = 100;          // ignore the first second of rest
  static const int SQ_N = 1200;              // 12 s: 3 x [2 s squeeze + 2 s relax]
  static constexpr float ON_FRAC = 0.25f;    // muscle ON above 25 % of full effort
  static constexpr float OFF_FRAC = 0.15f;   // muscle OFF below 15 % (hysteresis)

  Pipeline p;
  Phase phase = P_OFFSET;
  uint32_t cnt = 0;
  int dec = 0, k = 0;
  double offsetSum = 0, restSum = 0, restSum2 = 0;
  float offset = 0;
  float sqBuf[SQ_N];
  float noiseTop = 0, mvc = 1;
  float restMean = 0, base = 0, margin = 0.5f, span = 1;
  bool on = false, calibrated = false;

  void restart() {
    phase = P_OFFSET; cnt = 0; dec = 0; k = 0;
    offsetSum = restSum = restSum2 = 0;
    on = false; calibrated = false;
  }

  void sendReady() {
    char b[48];
    snprintf(b, sizeof b, "S READY %.2f %.2f %.1f", noiseTop, mvc, mvc / noiseTop);
    emit(b);
  }

  void command(const char *c) {
    if (!strcmp(c, "CAL")) { restart(); emit("S CAL"); }
    else if (!strcmp(c, "STATUS")) {
      const char *n = phase == P_REST ? "REST" : phase == P_SQUEEZE ? "SQUEEZE" : phase == P_RUN ? "RUN" : "BOOT";
      char b[32];
      snprintf(b, sizeof b, "S STATE %s 1", n);
      emit(b);
      if (calibrated) sendReady();
    }
  }

  void finishRest() {
    int n = REST_N - REST_SKIP;
    float mean = restSum / n;
    float sd = sqrt(fmax(0.0, restSum2 / n - (double)mean * mean));
    restMean = mean;
    noiseTop = mean + 3 * sd;                // top of the resting envelope
  }

  void finishSqueeze() {
    for (int i = 0; i < SQ_N; i++) if (!(fabsf(sqBuf[i]) < 1e9f)) sqBuf[i] = 0;   // drop non-numbers
    qsort(sqBuf, SQ_N, sizeof(float), cmpFloat);
    mvc = sqBuf[(int)(0.95f * SQ_N)];        // 95th percentile = full effort
    if (mvc < noiseTop + 1) mvc = noiseTop + 1;
    base = restMean;
    margin = fmaxf(noiseTop - restMean, 0.12f * restMean);
    span = mvc - noiseTop;
    calibrated = true;
    sendReady();
  }

  void feed(float v) {
    if (phase == P_OFFSET) {
      offsetSum += v;
      if (++cnt == OFFSET_N) { offset = offsetSum / OFFSET_N; phase = P_SETTLE; cnt = 0; }
      return;
    }
    float e = p.envelope(p.filtered(v, offset));
    if (phase == P_SETTLE) {
      if (++cnt == SETTLE_N) { phase = P_REST; cnt = 0; emit("S REST 5"); }
      return;
    }
    if (++dec < DECIM) return;
    dec = 0;

    if (phase == P_REST) {
      if (k >= REST_SKIP) { restSum += e; restSum2 += (double)e * e; }
      if (++k == REST_N) { finishRest(); phase = P_SQUEEZE; k = 0; emit("S SQUEEZE 1"); }
    } else if (phase == P_SQUEEZE) {
      sqBuf[k++] = e;
      if (k % 200 == 0 && k < SQ_N) {        // every 2 s switch squeeze <-> relax
        int seg = k / 200;
        char m[24];
        if (seg % 2) snprintf(m, sizeof m, "S RELAX %d", (seg + 1) / 2);
        else snprintf(m, sizeof m, "S SQUEEZE %d", seg / 2 + 1);
        emit(m);
      }
      if (k == SQ_N) { finishSqueeze(); phase = P_RUN; }
    } else {
      // track the resting level: down quickly, up slowly, only while the muscle is OFF
      if (e < base) base += 0.005f * (e - base);
      else if (!on && e < base + margin) base += 0.0005f * (e - base);
      float act = (e - (base + margin)) / span;
      if (act < 0) act = 0;
      if (act > 1) act = 1;
      if (!on && act > ON_FRAC) on = true;
      else if (on && act < OFF_FRAC) on = false;
      char b[40];
      snprintf(b, sizeof b, "A %d %d %.2f", (int)(act * 100 + 0.5f), on ? 1 : 0, e);
      emit(b);
    }
  }
};
