#include <WiFi.h>
#include <WiFiUdp.h>

// ==========================
// CONFIGURACIÓN RED RASPBERRY PI
// ==========================

const char* ssid = "RPI_AP";              // SSID del AP de la Raspberry Pi
const char* password = "123456789";       // Contraseña del AP
const char* server_ip = "192.168.4.1";    // IP de la Raspberry Pi (AP)
const int tcp_port = 5000;
const int udp_port = 5001;

WiFiClient tcpClient;
WiFiUDP udpClient;

bool usarUDP = false;

// ==========================
// GENERADOR DE PAYLOAD 10-512 BYTES
// ==========================

String generarPayloadAleatorio() {
    const char chars[] =
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz"
        "0123456789";

    int len = random(10, 513);   // Entre 10 y 512 bytes

    String s = "";
    s.reserve(len);

    for (int i = 0; i < len; i++) {
        s += chars[random(0, sizeof(chars) - 1)];
    }

    return s;
}

// ==========================
// ENVÍO TCP
// ==========================

void enviarTCP() {
    if (!tcpClient.connected()) return;

    String payload = generarPayloadAleatorio();
    tcpClient.print(payload);        // Envía como texto
    tcpClient.print("\n");           // Para delimitar

    Serial.print("[TCP] Enviado: ");
    Serial.println(payload);
}

// ==========================
// ENVÍO UDP
// ==========================

void enviarUDP() {
    String payload = generarPayloadAleatorio();

    udpClient.beginPacket(server_ip, udp_port);
    udpClient.print(payload);
    udpClient.endPacket();

    Serial.print("[UDP] Enviado: ");
    Serial.println(payload);
}

// ==========================
// DETECTAR MENSAJE DEL SERVIDOR TCP
// ==========================

void revisarMensajeControl() {
    while (tcpClient.available()) {
        String msg = tcpClient.readStringUntil('\n');
        msg.trim();

        if (msg == "SWITCH_TO_UDP") {
            Serial.println("🔄 CAMBIO A UDP ACTIVADO");
            usarUDP = true;
            tcpClient.stop();   // Cerrar TCP
            return;
        }
    }
}

// ==========================
// SETUP
// ==========================

void setup() {
    Serial.begin(115200);
    delay(1000);

    randomSeed(analogRead(0));

    Serial.println("\nConectando al AP de la Raspberry...");

    WiFi.begin(ssid, password);

    while (WiFi.status() != WL_CONNECTED) {
        Serial.print(".");
        delay(500);
    }

    Serial.println("\nWiFi conectada!");
    Serial.print("IP del ESP32: ");
    Serial.println(WiFi.localIP());

    // Conectar al servidor TCP de la Raspberry
    Serial.print("Conectando al servidor TCP ");
    Serial.print(server_ip);
    Serial.print(":");
    Serial.println(tcp_port);

    if (!tcpClient.connect(server_ip, tcp_port)) {
        Serial.println("❌ No se pudo conectar al servidor TCP");
    } else {
        Serial.println("✔ Conectado al servidor TCP");
    }

    // Inicializar UDP
    udpClient.begin(12345);  // Puerto local arbitrario
}

// ==========================
// LOOP PRINCIPAL
// ==========================

unsigned long ultimoEnvio = 0;
const unsigned long intervalo = 1000;  // 1 segundo

void loop() {
    if (!usarUDP) {
        // MODO TCP
        if (millis() - ultimoEnvio >= intervalo) {
            ultimoEnvio = millis();
            enviarTCP();
        }

        revisarMensajeControl();
    } 
    else {
        // MODO UDP
        if (millis() - ultimoEnvio >= intervalo) {
            ultimoEnvio = millis();
            enviarUDP();
        }
    }
}
