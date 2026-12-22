// IMU source: samples the LSM6DS3 FIFO and feeds the active JumpDetector.
#pragma once

#include <Arduino.h>
#include <LSM6DS3.h>
#include <Wire.h>

#include "../config/FirmwareConfig.h"
#include "ImuSampleSource.h"

class ImuSource : public ImuSampleSource {
 public:
  ImuSource(JumpDetector& detector, TransitionListener& listener)
      : ImuSampleSource(detector, listener), _imu(I2C_MODE, IMU_I2C_ADDRESS) {}

  bool begin() {
    pinMode(IMU_POWER_PIN, OUTPUT);
    digitalWrite(IMU_POWER_PIN, HIGH);  // turn the IMU on

    // Configure the IMU
    _imu.settings.gyroEnabled = 1;
    _imu.settings.gyroRange = 2000; //max deg/s
    _imu.settings.gyroBandWidth = 400; //Hz
    _imu.settings.gyroSampleRate = IMU_SAMPLE_RATE_HZ;

    _imu.settings.accelEnabled = 1;
    _imu.settings.accelRange = 16; //max g
    _imu.settings.accelBandWidth = 400; //Hz
    _imu.settings.accelSampleRate = IMU_SAMPLE_RATE_HZ;

    // Include both sensors in the FIFO.
    _imu.settings.gyroFifoEnabled = 1;
    _imu.settings.gyroFifoDecimation = 1;

    _imu.settings.accelFifoEnabled = 1;
    _imu.settings.accelFifoDecimation = 1;

    // FIFO configuration.
    _imu.settings.fifoSampleRate = IMU_SAMPLE_RATE_HZ;
    _imu.settings.fifoModeWord = 6; // continuous
    _imu.settings.fifoThreshold = 512;

    // Temperature is unnecessary
    _imu.settings.tempEnabled = 0;

    if (_imu.begin() != 0) return false;

    // set I2C to 400 kHz. Must be called after myIMU.begin()!
    Wire1.setClock(400000);

    _imu.fifoBegin();

    // workaround, the library always enables dataset 3 and 4
    _imu.writeRegister(LSM6DS3_ACC_GYRO_FIFO_CTRL4, 0);

    // wait a bit for everything to settle
    delay(10);

    // clear the FIFO, we are ready to go
    _imu.fifoClear();

    resetSampleClock();
    beginSamples();
    return true;
  }

  void poll() override {
    // Poll the FIFO
    int16_t status = _imu.fifoGetStatus();
    uint16_t words = status & 0x07FF;
#if DEBUG_SERIAL
    heartbeat("IMU", "last FIFO level = ", words);
#endif

    while (words >= IMU_WORDS_PER_SAMPLE) {
      RawImuSample sample;
      if (!readSample(sample)) {
        noteReadFailure();
        return;
      }
      const float dt = samplePeriodSeconds();
      processSample(sample, nextSampleTimeUs(), dt);
      words -= IMU_WORDS_PER_SAMPLE;
    }
  }

 private:
  LSM6DS3 _imu;

  // Native data format coming from the IMU
  static constexpr int IMU_WORDS_PER_SAMPLE = 6;

  bool readSample(RawImuSample& sample) {
    // One complete gyro + accel sample
    if (_imu.readRegisterRegion(reinterpret_cast<uint8_t *>(&sample), LSM6DS3_ACC_GYRO_FIFO_DATA_OUT_L, sizeof(sample)) != IMU_SUCCESS) return false;
    return true;
  }
};
