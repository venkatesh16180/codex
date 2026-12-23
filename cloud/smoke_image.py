"""Post Function URL events to a running emulator and check the replies (stdlib only)."""
import json
import time
import urllib.request

URL = 'http://localhost:9000/2015-03-31/functions/function/invocations'


def invoke(method, question=None):
    event = {'requestContext': {'http': {'method': method}},
             'body': json.dumps({'question': question}) if question else ''}
    request = urllib.request.Request(URL, data=json.dumps(event).encode())
    for attempt in range(30):
        try:
            start = time.time()
            with urllib.request.urlopen(request, timeout=300) as response:
                reply = json.load(response)
            print(method, repr(question), f'{time.time() - start:.1f}s', reply)
            return reply
        except OSError:
            if attempt == 29:
                raise
            time.sleep(1)


# Below the 0.3 floor: runs embedding and retrieval, never calls a model.
reply = invoke('POST', 'remember this number: 12')
assert reply['statusCode'] == 200, reply
body = json.loads(reply['body'])
assert body['model_called'] is False and body['top_score'] < 0.3, body

# Above the floor, with no AWS credentials: generation is attempted and must fail cleanly.
reply = invoke('POST', 'What does he say about death?')
assert reply['statusCode'] == 502, reply

assert invoke('GET')['statusCode'] == 405
print('smoke test passed')
