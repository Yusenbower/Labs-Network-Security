import threading
from flask import Flask, request

state = {"last_token": ""}

app_onion = Flask("OnionApp")


@app_onion.route('/', methods=['GET'])
def index():
    return "", 200


@app_onion.route('/claim', methods=['POST'])
def claim_post():
    token = request.data.decode('utf-8').strip()
    state["last_token"] = token
    return "", 200


app_status = Flask("StatusApp")


@app_status.route('/claim', methods=['GET'])
def claim_get():
    return state["last_token"], 200, {'Content-Type': 'text/plain'}


def run_onion():
    app_onion.run(host='127.0.0.1', port=5000)


def run_status():
    app_status.run(host='0.0.0.0', port=8090)


if __name__ == '__main__':
    t1 = threading.Thread(target=run_onion)
    t2 = threading.Thread(target=run_status)

    t1.start()
    t2.start()

    t1.join()
    t2.join()