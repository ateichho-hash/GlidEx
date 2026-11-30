#ifndef GLIDEX_SHARED_TYPES_H
#define GLIDEX_SHARED_TYPES_H

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string>

namespace glidex {

enum class Sender {
  PROBE,
  AIRCRAFT,
  PARACHUTE,
};

struct GeoPosition {
  double lat;
  double lon;
};

struct Altitude {
  bool has_alt_msl;
  double alt_msl;
  bool has_alt_agl;
  double alt_agl;
};

struct VelocityVector {
  double vx;
  double vy;
  double vz;
};

struct AtmosphericData {
  double pressure_pa;
  double temperature_c;
};

struct Mass {
  double mass_kg;
};

struct MessageEnvelope {
  std::string msg_type;
  std::uint64_t msg_id;
  std::uint64_t timestamp_ms;
  Sender sender;
  std::string payload_json;
  std::string checksum;
};

inline std::uint32_t crc32(const std::uint8_t* data, std::size_t length) {
  std::uint32_t crc = 0xFFFFFFFFu;
  for (std::size_t i = 0; i < length; ++i) {
    crc ^= data[i];
    for (unsigned int bit = 0; bit < 8; ++bit) {
      crc = (crc & 1u) ? ((crc >> 1) ^ 0xEDB88320u) : (crc >> 1);
    }
  }
  return crc ^ 0xFFFFFFFFu;
}

// canonical_json must be the compact, key-sorted UTF-8 envelope with checksum
// omitted, using the same encoding as shared/schemas.py.
inline bool checksum_valid(const std::uint8_t* canonical_json,
                           std::size_t length,
                           const char* expected_checksum) {
  if ((canonical_json == nullptr && length != 0) ||
      expected_checksum == nullptr || std::strlen(expected_checksum) != 8) {
    return false;
  }
  std::uint32_t expected = 0;
  for (std::size_t i = 0; i < 8; ++i) {
    const char digit = expected_checksum[i];
    unsigned int value;
    if (digit >= '0' && digit <= '9') {
      value = static_cast<unsigned int>(digit - '0');
    } else if (digit >= 'a' && digit <= 'f') {
      value = static_cast<unsigned int>(digit - 'a' + 10);
    } else if (digit >= 'A' && digit <= 'F') {
      value = static_cast<unsigned int>(digit - 'A' + 10);
    } else {
      return false;
    }
    expected = (expected << 4) | value;
  }
  if (expected_checksum[8] != '\0') {
    return false;
  }
  return crc32(canonical_json, length) == expected;
}

inline bool checksum_valid(const std::string& canonical_json,
                           const std::string& expected_checksum) {
  return checksum_valid(
      reinterpret_cast<const std::uint8_t*>(canonical_json.data()),
      canonical_json.size(), expected_checksum.c_str());
}

}  // namespace glidex

#endif  // GLIDEX_SHARED_TYPES_H
