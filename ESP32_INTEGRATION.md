# ESP32 Firmware Integration Guide

## Overview

This guide provides the C++ implementation for ESP32 devices to integrate with the O-RAN RIC controller for dynamic throughput allocation.

## Architecture

The ESP32 firmware must implement:

1. **Telemetry Publishing**: Send performance metrics to the RIC controller
2. **Control Subscription**: Receive allocated throughput limits from RIC
3. **Rate Limiting**: Enforce the allocated throughput dynamically

## MQTT Topics

### Telemetry Topic (Publish)

- **Topic**: `iot/telemetry`
- **Direction**: ESP32 → Raspberry Pi
- **QoS**: 0 or 1
- **Frequency**: Every 1-2 seconds

### Control Topic (Subscribe)

- **Topic**: `iot/control/<device_id>`
- **Direction**: Raspberry Pi → ESP32
- **QoS**: 1 (ensure delivery)

## Message Formats

### Telemetry Message (ESP32 → RIC)

```json
{
  "device_id": "device-001",
  "timestamp": "2025-12-06T12:34:56.789Z",
  "throughput": 350000,
  "latency": 45.2,
  "jitter": 5.1,
  "packet_loss": 0.02,
  "buffer_size": 8192,
  "requested_rate": 500
}
```

**Fields:**

- `device_id`: Unique device identifier (string)
- `timestamp`: ISO 8601 timestamp (string)
- `throughput`: Current throughput in **bps** (integer)
- `latency`: Round-trip latency in **ms** (float)
- `jitter`: Latency jitter in **ms** (float)
- `packet_loss`: Packet loss ratio 0.0-1.0 (float)
- `buffer_size`: **[IMPORTANT]** Send buffer size in bytes (integer) - used for demand estimation
- `requested_rate`: **[OPTIONAL]** Desired throughput in **Kbps** (integer)

**Critical for RIC**: The `buffer_size` field is the primary indicator for demand estimation. Higher buffer = higher demand = more bandwidth allocated.

### Control Message (RIC → ESP32)

```json
{
  "device_id": "device-001",
  "allocated_throughput_kbps": 450.75,
  "timestamp": "2025-12-06T12:34:57.123Z"
}
```

**Fields:**

- `device_id`: Target device identifier
- `allocated_throughput_kbps`: New throughput limit in **Kbps** (float)
- `timestamp`: Allocation timestamp

## ESP32 C++ Implementation

### Required Libraries

```cpp
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
```

Install via Arduino Library Manager:

- PubSubClient (by Nick O'Leary)
- ArduinoJson (by Benoit Blanchon)

### Configuration

```cpp
// WiFi Configuration
const char* WIFI_SSID = "your-network";
const char* WIFI_PASSWORD = "your-password";

// MQTT Configuration
const char* MQTT_BROKER = "192.168.1.100";  // Raspberry Pi IP
const int MQTT_PORT = 1883;
const char* DEVICE_ID = "device-001";  // Unique per ESP32

// Topics
const char* TELEMETRY_TOPIC = "iot/telemetry";
String controlTopic = String("iot/control/") + DEVICE_ID;

// Timing
const unsigned long TELEMETRY_INTERVAL_MS = 2000;  // 2 seconds

// Rate Control
float allocatedThroughputKbps = 500.0;  // Default allocation
float currentThroughputKbps = 0.0;
```

### Global Variables

```cpp
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

unsigned long lastTelemetryTime = 0;
unsigned long bytesTransmitted = 0;
unsigned long lastByteCount = 0;

// Ring buffer simulation
const int BUFFER_SIZE = 16384;  // 16KB buffer
int currentBufferUsage = 0;
```

### WiFi Setup

```cpp
void setupWiFi() {
  Serial.println("Connecting to WiFi...");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi connected!");
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());
}
```

### MQTT Callback (Receive Control Messages)

```cpp
void mqttCallback(char* topic, byte* payload, unsigned int length) {
  // Parse JSON control message
  StaticJsonDocument<256> doc;
  DeserializationError error = deserializeJson(doc, payload, length);

  if (error) {
    Serial.print("JSON parse error: ");
    Serial.println(error.c_str());
    return;
  }

  // Extract allocated throughput
  if (doc.containsKey("allocated_throughput_kbps")) {
    float newAllocation = doc["allocated_throughput_kbps"];

    Serial.print("🎯 RIC Allocation: ");
    Serial.print(newAllocation);
    Serial.println(" Kbps");

    // Update rate limiter
    allocatedThroughputKbps = newAllocation;
  }
}
```

### MQTT Setup

```cpp
void setupMQTT() {
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  mqttClient.setCallback(mqttCallback);
  mqttClient.setKeepAlive(60);

  connectMQTT();
}

void connectMQTT() {
  while (!mqttClient.connected()) {
    Serial.print("Connecting to MQTT broker...");

    if (mqttClient.connect(DEVICE_ID)) {
      Serial.println("connected!");

      // Subscribe to device-specific control topic
      mqttClient.subscribe(controlTopic.c_str(), 1);
      Serial.print("Subscribed to: ");
      Serial.println(controlTopic);
    } else {
      Serial.print("failed, rc=");
      Serial.print(mqttClient.state());
      Serial.println(" retrying in 5s");
      delay(5000);
    }
  }
}
```

### Telemetry Publishing

```cpp
void publishTelemetry() {
  // Calculate current throughput
  unsigned long now = millis();
  unsigned long elapsed = now - lastTelemetryTime;

  if (elapsed == 0) return;

  unsigned long bytesSent = bytesTransmitted - lastByteCount;
  currentThroughputKbps = (bytesSent * 8.0) / elapsed;  // Convert to Kbps
  float throughputBps = currentThroughputKbps * 1000.0;  // Convert to bps

  // Simulate latency (replace with actual measurement)
  float latency = random(20, 80) / 10.0;  // 2-8 ms
  float jitter = random(5, 30) / 10.0;    // 0.5-3 ms

  // Calculate buffer usage (critical for demand estimation)
  // In real implementation, this should be your actual send buffer status
  currentBufferUsage = random(0, BUFFER_SIZE);

  // Build JSON telemetry
  StaticJsonDocument<512> doc;
  doc["device_id"] = DEVICE_ID;
  doc["timestamp"] = getISO8601Timestamp();
  doc["throughput"] = (long)throughputBps;
  doc["latency"] = latency;
  doc["jitter"] = jitter;
  doc["packet_loss"] = 0.0;
  doc["buffer_size"] = currentBufferUsage;  // CRITICAL for RIC
  doc["requested_rate"] = (long)(allocatedThroughputKbps * 1.2);  // Request 20% more

  // Serialize and publish
  char buffer[512];
  serializeJson(doc, buffer);

  if (mqttClient.publish(TELEMETRY_TOPIC, buffer, false)) {
    Serial.print("📊 Telemetry: ");
    Serial.print(currentThroughputKbps);
    Serial.print(" Kbps, Buffer: ");
    Serial.print(currentBufferUsage);
    Serial.println(" bytes");
  } else {
    Serial.println("❌ Telemetry publish failed");
  }

  // Update counters
  lastByteCount = bytesTransmitted;
  lastTelemetryTime = now;
}

String getISO8601Timestamp() {
  // Simple timestamp - replace with NTP time if available
  unsigned long ms = millis();
  char timestamp[32];
  snprintf(timestamp, sizeof(timestamp), "2025-12-06T%02lu:%02lu:%02lu.%03luZ",
           (ms / 3600000) % 24, (ms / 60000) % 60, (ms / 1000) % 60, ms % 1000);
  return String(timestamp);
}
```

### Rate Limiting (Enforcement)

```cpp
bool canSendPacket(int packetSize) {
  // Calculate time window for rate limiting
  unsigned long now = millis();
  static unsigned long windowStart = now;
  static unsigned long bytesInWindow = 0;

  // 1-second sliding window
  if (now - windowStart >= 1000) {
    windowStart = now;
    bytesInWindow = 0;
  }

  // Convert allocated Kbps to bytes per second
  unsigned long maxBytesPerSecond = (allocatedThroughputKbps * 1000) / 8;

  // Check if sending would exceed allocation
  if (bytesInWindow + packetSize <= maxBytesPerSecond) {
    bytesInWindow += packetSize;
    bytesTransmitted += packetSize;
    return true;
  }

  return false;  // Rate limit exceeded
}

void sendData() {
  // Simulate data transmission
  int packetSize = 1024;  // 1KB packet

  if (canSendPacket(packetSize)) {
    // Send packet (replace with actual transmission code)
    // e.g., UDP send, HTTP POST, etc.
    Serial.print("✓ Sent packet: ");
    Serial.print(packetSize);
    Serial.println(" bytes");

    // Simulate network delay
    delay(10);
  } else {
    Serial.println("⚠ Rate limit reached, packet dropped");
    delay(50);  // Back off
  }
}
```

### Main Setup and Loop

```cpp
void setup() {
  Serial.begin(115200);
  Serial.println("\n🎯 ESP32 RIC-Enabled IoT Device");
  Serial.print("Device ID: ");
  Serial.println(DEVICE_ID);

  setupWiFi();
  setupMQTT();

  lastTelemetryTime = millis();
  Serial.println("✓ System ready\n");
}

void loop() {
  // Maintain MQTT connection
  if (!mqttClient.connected()) {
    connectMQTT();
  }
  mqttClient.loop();

  // Publish telemetry periodically
  unsigned long now = millis();
  if (now - lastTelemetryTime >= TELEMETRY_INTERVAL_MS) {
    publishTelemetry();
  }

  // Simulate data transmission with rate limiting
  sendData();

  delay(10);
}
```

## Testing the Implementation

### 1. Start Mosquitto MQTT Broker (Raspberry Pi)

```bash
sudo systemctl start mosquitto
sudo systemctl enable mosquitto
```

### 2. Configure Environment (Raspberry Pi)

```bash
cd ECE693E-ORAN-Baseline
cp .env.example .env
# Edit .env to set RIC_ENABLED=true
```

### 3. Start RIC Controller (Raspberry Pi)

```bash
# Option 1: RIC-enabled dashboard
uv run src/main.py --ric-dashboard

# Option 2: RIC-enabled logger
uv run src/main.py --ric-logger
```

### 4. Flash and Run ESP32 Firmware

Upload the firmware to your ESP32s, ensuring each device has a unique `DEVICE_ID`.

### 5. Monitor Allocations

Watch the Raspberry Pi console or web dashboard to see:

- Incoming telemetry from ESP32s
- Computed demand estimates
- Proportional bandwidth allocations
- Enforcement via MQTT control messages

## Expected Behavior

1. **Equal Baseline**: If all ESP32s have similar buffer levels, they receive equal allocation (e.g., 500 Kbps each for 3 devices with 1500 Kbps total)

2. **High Demand Device**: If device-001 has buffer_size=15000 and others have buffer_size=1000, device-001 will receive proportionally more bandwidth

3. **Dynamic Adaptation**: As buffer levels change, the RIC controller recomputes allocations every 2 seconds (configurable)

## Troubleshooting

### ESP32 not connecting to MQTT

- Check Raspberry Pi IP address in `MQTT_BROKER`
- Verify network connectivity: `ping <raspberry-pi-ip>`
- Check Mosquitto is running: `sudo systemctl status mosquitto`

### No control messages received

- Verify subscription: Check serial output for "Subscribed to: iot/control/device-xxx"
- Check RIC_ENABLED=true in Raspberry Pi `.env`
- Verify device_id matches in both ESP32 and control topic

### Rate limiting not working

- Ensure `canSendPacket()` is called before every transmission
- Check `allocatedThroughputKbps` is being updated in callback
- Verify units: allocations are in Kbps, convert to bytes/sec for limiting

## Advanced: Custom Demand Metrics

To use custom demand metrics instead of buffer_size:

1. **ESP32**: Add custom field to telemetry JSON:

```cpp
doc["custom_demand_metric"] = yourMetric;
```

2. **RIC Controller**: Modify `estimate_demand()` in `ric_controller.py`:

```python
if 'custom_demand_metric' in telemetry:
    return telemetry['custom_demand_metric']
```

## References

- O-RAN Architecture: https://www.o-ran.org/
- RIC xApp Development: https://docs.o-ran-sc.org/
- PubSubClient Library: https://pubsubclient.knolleary.net/
- ArduinoJson: https://arduinojson.org/

## Support

For issues or questions, refer to the main project README.md or open an issue on the project repository.
