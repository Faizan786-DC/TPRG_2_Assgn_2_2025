# Faizan Patel
# 10998579

import socket
import json

s = socket.socket()
host = '10.102.13.60'  
port = 5000

s.connect((host, port))

data = s.recv(1024).decode()
info = json.loads(data)

print("---- VCGENCMD DATA ----")
for key, value in info.items():
    print(f"{key}: {value}")

s.close()
