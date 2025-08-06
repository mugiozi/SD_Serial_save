#include <Arduino.h>
#include <SPI.h>
#include <SD.h>

// ご指定のGPIOに対応したSPIピン設定
#define CS_PIN   33
#define MOSI_PIN 23
#define MISO_PIN 19
#define SCK_PIN  22

void listCSVFiles() {
  File root = SD.open("/");
  while (File entry = root.openNextFile()) {
    if (!entry.isDirectory()) {
      String filename = entry.name();
      if (filename.endsWith(".CSV")) {
        Serial.println(filename);
      }
    }
    entry.close();
  }
  root.close();
}

void sendFileContent(String filename) {
  File file = SD.open("/" + filename);
  if (!file) {
    Serial.println("ERR_OPEN");
    return;
  }
  while (file.available()) {
    Serial.write(file.read());
  }
  Serial.println();
  Serial.println("EOF");
  file.close();
}

void deleteFile(String filename) {
  SD.remove("/" + filename);
}

void deleteAllCSV() {
  File root = SD.open("/");
  while (File entry = root.openNextFile()) {
    if (!entry.isDirectory()) {
      String filename = entry.name();
      if (filename.endsWith(".CSV")) {
        SD.remove("/" + filename);
      }
    }
    entry.close();
  }
  root.close();
}

void setup() {
  Serial.begin(115200);
  while (!Serial);

  // 指定ピンでSPI開始
  SPI.begin(SCK_PIN, MISO_PIN, MOSI_PIN, CS_PIN);

  if (!SD.begin(CS_PIN)) {
    Serial.println("SD_INIT_FAIL");
    return;
  }

  Serial.println("READY");
}

void loop() {
  if (Serial.available()) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "LIST") {
      listCSVFiles();
    } else if (command.startsWith("READ ")) {
      sendFileContent(command.substring(5));
    } else if (command.startsWith("DELETE ")) {
      deleteFile(command.substring(7));
    } else if (command == "DELETEALL") {
      deleteAllCSV();
    }
  }
}




// //SDモジュールのSPI通信回路テストコード
// #include <Arduino.h>
// #include <SPI.h>
// #include <SD.h>

// // Atom Matrix 用のSDカード SPIピン割り当て
// #define CS_PIN   33
// #define MOSI_PIN 23
// #define MISO_PIN 19
// #define SCK_PIN  22

// void setup() {
//   Serial.begin(115200);
//   while (!Serial);

//   SPI.begin(SCK_PIN, MISO_PIN, MOSI_PIN, CS_PIN);
//   if (!SD.begin(CS_PIN)) {
//     Serial.println("SD INIT FAILED");
//     return;
//   }

//   Serial.println("SD INIT SUCCESS");
// }

// void loop() {
//   if (!SD.begin(CS_PIN)) {
//     Serial.println("SD INIT FAILED");
//     delay(1000);
//     return;
//   }

//   int csvCount = 0;
//   File root = SD.open("/");
//   while (true) {
//     File entry = root.openNextFile();
//     if (!entry) break;

//     String name = entry.name();
//     if (!entry.isDirectory() && name.endsWith(".CSV")) {
//       csvCount++;
//     }
//     entry.close();
//   }
//   root.close();

//   Serial.print("CSV files found: ");
//   Serial.println(csvCount);

//   delay(1000);  // 1秒ごとにチェック
// }
