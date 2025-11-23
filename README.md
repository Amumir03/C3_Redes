README – Proyecto de Comunicación ESP32 ↔ Raspberry Pi 5 (Bookworm)

Este proyecto integra un ESP32, una Raspberry Pi 5 con Raspberry Pi OS
Bookworm y un servidor unificado que opera simultáneamente en TCP y UDP
para monitoreo y comunicación bidireccional.

Incluye tres componentes principales:

------------------------------------------------------------------------

1. iniciar_ap.txt

Archivo informativo que contiene comandos que deben copiarse en la
consola de la Raspberry Pi 5 para activar o desactivar un Punto de
Acceso (Access Point).

Este método se utiliza porque en Raspberry Pi OS Bookworm,
NetworkManager gestiona las redes y puede interferir con hostapd y
dnsmasq.

🔵 Activar Access Point

Comandos extraídos de iniciar_ap.txt:

    sudo systemctl stop NetworkManager
    sudo systemctl disable NetworkManager
    sudo systemctl stop wpa_supplicant
    sudo systemctl disable wpa_supplicant

    sudo systemctl stop hostapd
    sudo systemctl stop dnsmasq
    sudo systemctl start hostapd
    sudo systemctl start dnsmasq

Con esto, la Raspberry Pi 5 queda emitendo una red WiFi para que el
ESP32 pueda conectarse.

------------------------------------------------------------------------

🔴 Desactivar Access Point

Comando completo para volver al modo normal (NetworkManager activo):

    sudo systemctl stop hostapd && sudo systemctl stop dnsmasq && sudo systemctl enable NetworkManager && sudo systemctl enable wpa_supplicant && sudo systemctl start NetworkManager && sudo systemctl start wpa_supplicant

Esto devuelve la Raspberry Pi 5 a su funcionamiento original bajo
NetworkManager.

------------------------------------------------------------------------

2. tcp_udp_esp32.ino

Archivo Arduino destinado al ESP32.
Funciones principales:

-   Conexión al Access Point creado por la Raspberry Pi 5.
-   Comunicación TCP y UDP simultánea.
-   Envío de métricas como RTT, jitter y pérdida de paquetes.
-   Manejo de reconexión automática.
-   Registro y envío periódico de datos.

Este archivo debe cargarse en el ESP32 mediante Arduino IDE o
PlatformIO.

------------------------------------------------------------------------

3. rpi_server_unificado.py

Servidor Python que corre en la Raspberry Pi.
Opera como servidor:

-   TCP: Recibe conexiones y mensajes del ESP32.
-   UDP: Recibe paquetes para medición de latencia o telemetría.
-   Guarda datos opcionalmente en CSV.
-   Atiende múltiples clientes.

Ejemplo de ejecución:

    python3 rpi_server_unificado.py

------------------------------------------------------------------------

Requisitos del Sistema

Raspberry Pi 5 (Bookworm)

-   Raspberry Pi OS Bookworm.
-   Servicios instalados:
    -   hostapd
    -   dnsmasq
    -   NetworkManager (solo para modo cliente)
-   Python 3.x

ESP32

-   Soporte WiFi.
-   Arduino IDE / PlatformIO.
-   Librerías: WiFi, WiFiUdp, WiFiClient.

------------------------------------------------------------------------

Estructura del Proyecto

    /proyecto_red
    │
    ├── iniciar_ap.txt
    ├── tcp_udp_esp32.ino
    ├── rpi_server_unificado.py
    └── README.txt

------------------------------------------------------------------------

Flujo de Ejecución Recomendado

1.  Activar AP en la Raspberry Pi 5
    Copiar desde iniciar_ap.txt los comandos de activación.

2.  Lanzar el servidor en la Raspberry Pi

        python3 rpi_server_unificado.py

3.  Cargar el código del ESP32
    Usar Arduino IDE o PlatformIO para subir tcp_udp_esp32.ino.

4.  Monitorear resultados

    -   Revisar la consola del ESP32.
    -   Ver datos guardados en el CSV.
    -   Observar tráfico TCP/UDP en tiempo real.

------------------------------------------------------------------------
