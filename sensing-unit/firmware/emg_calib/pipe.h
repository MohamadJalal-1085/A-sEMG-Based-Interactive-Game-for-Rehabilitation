// pipe.h - signal chain: spike filter -> remove offset -> band-pass 20-450 Hz + 50 Hz notch -> RMS envelope.
#include <math.h>

struct Biquad {
  float b0, b1, b2, a1, a2;
  float z1 = 0, z2 = 0;
  float process(float x) {
    float y = b0 * x + z1;
    z1 = b1 * x - a1 * y + z2;
    z2 = b2 * x - a2 * y;
    return y;
  }
};

const int WIN = 450;                     // RMS window: 450 samples = 150 ms at 3000 Hz

struct Pipeline {
  Biquad bq[N_SECTIONS];
  float m0 = 0, m1 = 0, m2 = 0;
  float buf[WIN] = {0};
  int idx = 0;
  double sum = 0;

  Pipeline() {
    for (int i = 0; i < N_SECTIONS; i++) {
      bq[i].b0 = SOS[i][0]; bq[i].b1 = SOS[i][1]; bq[i].b2 = SOS[i][2];
      bq[i].a1 = SOS[i][3]; bq[i].a2 = SOS[i][4];
    }
  }

  float median3(float x) {               // removes single-sample ADC spikes
    m2 = m1; m1 = m0; m0 = x;
    float a = m0, b = m1, c = m2;
    if (a > b) { float t = a; a = b; b = t; }
    if (b > c) { float t = b; b = c; c = t; }
    if (a > b) { float t = a; a = b; b = t; }
    return b;
  }

  float filtered(float raw, float offset) {
    float v = median3(raw) - offset;
    for (int i = 0; i < N_SECTIONS; i++) v = bq[i].process(v);
    if (!(fabsf(v) < 1e6f)) {            // NaN or infinite: reset so it cannot poison the filter memory
      for (int i = 0; i < N_SECTIONS; i++) { bq[i].z1 = 0; bq[i].z2 = 0; }
      m0 = m1 = m2 = offset;
      v = 0;
    }
    return v;
  }

  float envelope(float f) {
    sum -= buf[idx];
    buf[idx] = f * f;
    sum += buf[idx];
    idx = (idx + 1) % WIN;
    float s = (float)(sum / WIN);
    if (!(s > 0)) s = 0;                 // rounding can leave the running sum a hair below zero
    return sqrtf(s);
  }
};
