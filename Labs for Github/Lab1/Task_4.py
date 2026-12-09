import asyncio
import hashlib
from quart import Quart, request
from hypercorn.config import Config
from hypercorn.asyncio import serve

app = Quart(__name__)


@app.route('/', methods=['GET'])
async def index():
    return "", 200, {'Alt-Svc': 'h3=":4433"'}


@app.route('/proto', methods=['GET'])
async def proto():
    scope = request.scope
    http_version = scope.get('http_version', '1.1')
    scheme = scope.get('scheme', 'https')

    if http_version == '3' or (scheme == 'https' and scope.get('type') == 'quic'):
        protocol = "HTTP/3"
    elif http_version == '2':
        protocol = "HTTP/2"
    else:
        protocol = "HTTP/1.1"

    return protocol, 200, {'Content-Type': 'text/plain'}


@app.route('/hash', methods=['POST'])
async def hash_body():
    body = await request.get_data()
    sha256_hex = hashlib.sha256(body).hexdigest()
    return sha256_hex, 200, {'Content-Type': 'text/plain'}


if __name__ == '__main__':
    config = Config()
    config.bind = ["0.0.0.0:4433"]
    config.quic_bind = ["0.0.0.0:4433"]
    config.certfile = "cert.pem"
    config.keyfile = "key.pem"

    print("Starting HTTP/3 and HTTPS server on port 4433...")
    asyncio.run(serve(app, config))