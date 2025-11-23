#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
SERVIDOR RASPBERRY PI 5 (UNIFICADO)
TCP + UDP + LOG + GRAFICOS
Recibe 30 TCP → envía SWITCH_TO_UDP → recibe UDP → genera 8 gráficos (4 TCP, 4 UDP)
"""

import socket
import threading
import csv
import os
import time
from datetime import datetime
import matplotlib.pyplot as plt
import numpy as np

# ==========================
# CONFIGURACIÓN
# ==========================

SERVER_IP = "0.0.0.0"
TCP_PORT = 5000
UDP_PORT = 5001

CONTROL_MESSAGE = "SWITCH_TO_UDP"
LOG_FILE = "datos_recibidos.csv"

TCP_MINIMO = 30
UDP_MINIMO = 30

lock_csv = threading.Lock()
udp_count = 0

# ==========================
# CSV
# ==========================

def inicializar_csv():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "protocolo", "ip", "puerto", "largo", "payload"])

def registrar(protocolo, ip, puerto, data: bytes):
    ts = datetime.now().isoformat()
    payload = data.decode("utf-8", errors="replace")
    largo = len(data)

    print(f"[{ts}] [{protocolo}] {ip}:{puerto} len={largo} -> {payload[:80]}")

    with lock_csv:
        with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([ts, protocolo, ip, puerto, largo, payload])

# ==========================
# PROCESAR DATOS PARA GRAFICOS
# ==========================

def cargar_datos(protocolo):
    tiempos, valores_prom, payload_sizes = [], [], []

    with open(LOG_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            if row["protocolo"] != protocolo:
                continue

            ts = datetime.fromisoformat(row["timestamp"])
            payload = row["payload"]
            largo = int(row["largo"])

            lista = [ord(c) for c in payload]
            prom = sum(lista) / len(lista) if lista else 0

            tiempos.append(ts)
            valores_prom.append(prom)
            payload_sizes.append(largo)

    return tiempos, valores_prom, payload_sizes

# ==========================
# 4 GRAFICOS POR PROTOCOLO
# ==========================

def graficar_protocolo(protocolo):
    print(f"📊 Generando gráficos para {protocolo}...")

    tiempos, valores, payload_sizes = cargar_datos(protocolo)

    if not tiempos:
        print(f"❌ No hay datos para {protocolo}")
        return

    # tiempo relativo
    t0 = tiempos[0]
    t_rel = [(t - t0).total_seconds() for t in tiempos]

    # pseudo-jitter
    jitter_vals = [abs(valores[i] - valores[i-1]) for i in range(1, len(valores))]
    jitter_t = t_rel[1:]

    # throughput estimado (Mbps)
    throughput_t, throughput_vals = [], []
    ventana = 2  # segundos

    for i in range(len(t_rel)):
        t_actual = t_rel[i]
        inicio = t_actual - ventana

        bytes_en_ventana = sum(
            payload_sizes[j]
            for j in range(len(t_rel))
            if inicio <= t_rel[j] <= t_actual
        )

        throughput = (bytes_en_ventana * 8) / 1_000_000
        throughput_t.append(t_actual)
        throughput_vals.append(throughput)

    # FIGURA 2x2
    plt.figure(figsize=(13, 10))

    # 1) Promedio ASCII vs tiempo
    plt.subplot(2, 2, 1)
    plt.plot(t_rel, valores, marker="o")
    plt.title("1. Promedio ASCII vs Tiempo")
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Promedio ASCII")
    plt.grid(True)

    # 2) Payload vs promedio
    plt.subplot(2, 2, 2)
    plt.scatter(payload_sizes, valores, s=12, alpha=0.7)
    plt.title("2. Payload (bytes) vs Valor Promedio")
    plt.xlabel("Payload (bytes)")
    plt.ylabel("Promedio ASCII")
    plt.grid(True)

    # 3) Pseudo-jitter
    plt.subplot(2, 2, 3)
    plt.plot(jitter_t, jitter_vals, marker="x", color="green")
    plt.title("3. Variación entre mensajes (jitter)")
    plt.xlabel("Tiempo (s)")
    plt.ylabel("|Δvalor|")
    plt.grid(True)

    # 4) Throughput
    plt.subplot(2, 2, 4)
    plt.plot(throughput_t, throughput_vals, marker="o", color="red")
    plt.title("4. Throughputs (Mbps)")
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Mbps")
    plt.grid(True)

    plt.suptitle(f"Gráficos {protocolo}", fontsize=15)
    plt.tight_layout(rect=[0, 0, 1, 0.96])

    nombre_png = f"graficos_{protocolo}.png"
    plt.savefig(nombre_png)
    plt.close()

    print(f"✔ Gráficos guardados en: {nombre_png}")

# ==========================
# SERVIDOR UDP (THREAD)
# ==========================

def udp_server():
    global udp_count

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind((SERVER_IP, UDP_PORT))
        print(f"[UDP] Escuchando en {UDP_PORT}")

        while True:
            data, addr = s.recvfrom(2048)
            ip, puerto = addr
            registrar("UDP", ip, puerto, data)
            udp_count += 1

# ==========================
# SERVIDOR TCP
# ==========================

def tcp_server():
    contador = 0

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((SERVER_IP, TCP_PORT))
        s.listen(1)

        print(f"[TCP] Escuchando en {TCP_PORT}")
        conn, addr = s.accept()
        ip, puerto = addr

        print(f"[TCP] Conexión aceptada de {ip}:{puerto}")

        with conn:
            while True:
                data = conn.recv(2048)
                if not data:
                    print("[TCP] Cliente cerró la conexión.")
                    break

                registrar("TCP", ip, puerto, data)
                contador += 1

                if contador == TCP_MINIMO:
                    print(f"[TCP] Enviando control: {CONTROL_MESSAGE}")
                    conn.sendall((CONTROL_MESSAGE + "\n").encode("utf-8"))
                    break

        print("[TCP] Terminado TCP")

# ==========================
# MAIN
# ==========================

def main():
    global udp_count

    inicializar_csv()

    # Hilo UDP
    hilo_udp = threading.Thread(target=udp_server, daemon=True)
    hilo_udp.start()

    # Recibir TCP → enviar SWITCH
    tcp_server()

    # Esperar UDP
    print("⏳ Esperando 30 mensajes UDP...")
    while udp_count < UDP_MINIMO:
        time.sleep(0.3)

    print(f"✔ UDP recibidos: {udp_count}")

    # Graficar ambos
    graficar_protocolo("TCP")
    graficar_protocolo("UDP")

    print("\n✔ PROCESO COMPLETO\n")

if __name__ == "__main__":
    main()
