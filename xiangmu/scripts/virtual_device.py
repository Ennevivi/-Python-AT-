#!/usr/bin/env python3
"""
虚拟设备模拟器 —— TCP 服务器，监听 localhost:9000。

支持的 AT 指令：
    AT+VERSION  -> 返回固件版本
    AT+TEMP     -> 返回当前温度
    AT+REBOOT   -> 返回重启提示并断开连接
    其他         -> 返回 ERROR

使用方法：
    python scripts/virtual_device.py

Linux / macOS 下可执行：
    chmod +x scripts/virtual_device.py
    ./scripts/virtual_device.py
"""

import socket
import sys

HOST = "localhost"
PORT = 9000

COMMANDS = {
    "AT+VERSION": "v2.1.3",
    "AT+TEMP": "TEMP:36.5C",
    "AT+REBOOT": "Rebooting...",
}


def handle_client(conn: socket.socket, addr: tuple) -> None:
    """处理单个客户端连接。"""
    print(f"[连接] 客户端 {addr} 已连接")
    buffer = ""

    try:
        while True:
            data = conn.recv(1024)
            if not data:
                print(f"[连接] 客户端 {addr} 已断开")
                break

            buffer += data.decode("utf-8")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                print(f"[收到] {addr}: {line}")

                if line in COMMANDS:
                    reply = COMMANDS[line]
                else:
                    reply = "ERROR"

                print(f"[回复] {addr}: {reply}")

                try:
                    conn.sendall((reply + "\n").encode("utf-8"))
                except OSError as e:
                    print(f"[错误] 发送失败: {e}")
                    return

                if line == "AT+REBOOT":
                    print(f"[模拟] 设备重启中，断开 {addr}...")
                    conn.close()
                    return

    except ConnectionResetError:
        print(f"[连接] 客户端 {addr} 连接重置")
    finally:
        try:
            conn.close()
        except OSError:
            pass


def main() -> None:
    print(f"虚拟设备启动中，监听 {HOST}:{PORT} ...")
    print("支持的指令: AT+VERSION, AT+TEMP, AT+REBOOT")
    print("按 Ctrl+C 停止服务\n")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen(5)

        try:
            while True:
                conn, addr = server.accept()
                handle_client(conn, addr)
        except KeyboardInterrupt:
            print("\n[关闭] 收到中断信号，正在停止服务...")
        finally:
            print("[关闭] 虚拟设备已停止")


if __name__ == "__main__":
    main()
