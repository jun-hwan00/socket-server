import os
import socket
from datetime import datetime
import re

class SocketServer:
    def __init__(self, host='127.0.0.1', port=8000):
        self.host = host
        self.port = port
        self.DIR_PATH = './request'
        self.IMAGE_PATH = './images'
        self.createDir(self.DIR_PATH)
        self.createDir(self.IMAGE_PATH)
        
    def createDir(self, path):
        """디렉토리 생성"""
        try:
            if not os.path.exists(path):
                os.makedirs(path)
        except OSError:
            print(f"Error: Failed to create the directory: {path}")
    
    def save_request(self, data):
        """실습 1: 요청 데이터를 bin 파일로 저장"""
        timestamp = datetime.now().strftime('%Y-%m-%d-%H-%M-%S')
        filename = f"{timestamp}.bin"
        filepath = os.path.join(self.DIR_PATH, filename)
        
        with open(filepath, 'wb') as f:
            f.write(data)
        print(f"Request saved: {filepath}")
        return filepath
    
    def extract_boundary(self, data):
        """멀티파트 boundary 추출"""
        try:
            header = data.split(b'\r\n\r\n')[0].decode('utf-8', errors='ignore')
            for line in header.split('\r\n'):
                if 'boundary=' in line.lower():
                    boundary = line.split('boundary=')[-1].strip()
                    return boundary.encode()
        except:
            pass
        return None
    
    def parse_multipart(self, data, boundary):
        """실습 2: 멀티파트 데이터에서 이미지 추출"""
        if not boundary:
            return None
        
        # boundary로 데이터 분할
        parts = data.split(b'--' + boundary)
        
        for part in parts:
            if b'Content-Type: image/' in part or b'type=image/' in part:
                try:
                    # 헤더와 본문 분리
                    if b'\r\n\r\n' in part:
                        header, body = part.split(b'\r\n\r\n', 1)
                        
                        # 파일명 추출
                        filename_match = re.search(b'filename="([^"]+)"', header)
                        if filename_match:
                            original_filename = filename_match.group(1).decode('utf-8', errors='ignore')
                        else:
                            original_filename = 'image.jpg'
                        
                        # 마지막 boundary 제거
                        body = body.split(b'\r\n--')[0]
                        
                        # 이미지 저장
                        timestamp = datetime.now().strftime('%Y-%m-%d-%H-%M-%S')
                        ext = os.path.splitext(original_filename)[1] or '.jpg'
                        save_filename = f"{timestamp}{ext}"
                        save_path = os.path.join(self.IMAGE_PATH, save_filename)
                        
                        with open(save_path, 'wb') as f:
                            f.write(body)
                        
                        print(f"Image saved: {save_path}")
                        return save_path
                except Exception as e:
                    print(f"Error extracting image: {e}")
        
        return None
    
    def create_response(self, request_file, image_file):
        """HTTP 응답 생성"""
        response_body = f"""<html>
<head>
    <title>Socket Server</title>
</head>
<body>
    <h1>Request Processed Successfully</h1>
    <p>Request saved: {request_file}</p>
    <p>Image saved: {image_file if image_file else 'No image found'}</p>
</body>
</html>"""
        
        response = f"""HTTP/1.1 200 OK
Server: socket server v0.1
Content-Type: text/html; charset=utf-8
Content-Length: {len(response_body.encode())}

{response_body}"""
        
        return response.encode()
    
    def run(self):
        """서버 실행"""
        # 소켓 생성
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_sock.bind((self.host, self.port))
        server_sock.listen(10)
        
        print(f"Start the socket server on {self.host}:{self.port}...")
        print("Press Ctrl+C to stop the server\n")
        
        try:
            while True:
                clnt_sock, req_addr = server_sock.accept()
                clnt_sock.settimeout(5)
                
                print(f"Request from: {req_addr}")
                
                try:
                    # 요청 데이터 수신
                    request_data = b""
                    while True:
                        chunk = clnt_sock.recv(4096)
                        if not chunk:
                            break
                        request_data += chunk
                        
                        # Content-Length 확인하여 전체 데이터 수신 여부 판단
                        if b'\r\n\r\n' in request_data:
                            headers = request_data.split(b'\r\n\r\n')[0]
                            if b'Content-Length:' in headers:
                                content_length_match = re.search(b'Content-Length: (\d+)', headers)
                                if content_length_match:
                                    content_length = int(content_length_match.group(1))
                                    body_start = request_data.find(b'\r\n\r\n') + 4
                                    if len(request_data) - body_start >= content_length:
                                        break
                    
                    if request_data:
                        # 실습 1: 요청 저장
                        request_file = self.save_request(request_data)
                        
                        # 실습 2: 이미지 추출
                        boundary = self.extract_boundary(request_data)
                        image_file = self.parse_multipart(request_data, boundary)
                        
                        # 응답 전송
                        response = self.create_response(request_file, image_file)
                        clnt_sock.sendall(response)
                    
                except socket.timeout:
                    print("Request timeout")
                except Exception as e:
                    print(f"Error processing request: {e}")
                finally:
                    clnt_sock.close()
                    
        except KeyboardInterrupt:
            print("\nStopping the server...")
        finally:
            server_sock.close()

if __name__ == '__main__':
    server = SocketServer('127.0.0.1', 8000)
    server.run()