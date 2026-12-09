import secrets
import ssl
import threading
from flask import Flask, request, jsonify, make_response

app_main = Flask("MainApp")
sessions = {}


@app_main.route('/', methods=['GET'])
def index():
    return "", 200


@app_main.route('/login', methods=['POST'])
def login():
    if request.mimetype != 'application/json':
        return "", 415
    try:
        data = request.get_json(force=True)
    except Exception:
        return "", 400

    if not isinstance(data, dict):
        return "", 400

    user = data.get("user")
    password = data.get("password")

    if password != "netsec" or not user:
        return "", 401

    session_token = secrets.token_hex(16)
    sessions[session_token] = user

    response = make_response("", 200)
    response.set_cookie(
        'session',
        session_token,
        secure=True,
        httponly=True,
        samesite='Lax'
    )
    return response


@app_main.route('/me', methods=['GET'])
def me():
    token = request.cookies.get('session')
    if not token or token not in sessions:
        return "", 401
    return jsonify({"user": sessions[token]}), 200


app_mtls = Flask("MTLSApp")


@app_mtls.route('/whoami', methods=['GET'])
def whoami():
    client_cn = "unknown"
    try:
        sock = request.environ.get('werkzeug.socket')
        if not sock and hasattr(request.environ.get('wsgi.input'), 'raw'):
            sock = request.environ.get('wsgi.input').raw._sock

        if hasattr(sock, 'getpeercert'):
            cert = sock.getpeercert()
            if cert:
                subject = cert.get('subject', ())
                for rdn in subject:
                    for key, value in rdn:
                        if key == 'commonName':
                            client_cn = value
                            break
    except Exception as e:
        print(f"Error extracting client cert CN: {e}")

    if client_cn == "unknown":
        client_cn = request.environ.get('SSL_CLIENT_S_DN_CN', 'unknown')

    return client_cn, 200, {'Content-Type': 'text/plain'}


def run_main_server():
    app_main.run(
        host='0.0.0.0',
        port=8443,
        ssl_context=('cert.pem', 'key.pem')
    )


def run_mtls_server():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile='cert.pem', keyfile='key.pem')
    context.load_verify_locations(cafile='ca.crt')
    context.verify_mode = ssl.CERT_REQUIRED

    app_mtls.run(
        host='0.0.0.0',
        port=8444,
        ssl_context=context
    )


if __name__ == '__main__':
    t1 = threading.Thread(target=run_main_server)
    t2 = threading.Thread(target=run_mtls_server)

    t1.start()
    t2.start()

    t1.join()
    t2.join()