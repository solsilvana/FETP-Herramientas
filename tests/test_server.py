import unittest,io,json,types
import server
import test_v2
class ServerTests(unittest.TestCase):
    def request(self,payload,token=None,host='127.0.0.1:8058',origin=None):
        h=server.Handler.__new__(server.Handler);raw=json.dumps(payload).encode();h.rfile=io.BytesIO(raw);h.wfile=io.BytesIO();h.path='/api/report';h.server=types.SimpleNamespace(server_port=8058);h.headers={'Host':host,'Content-Length':str(len(raw)),'X-Lab-Token':token or server.TOKEN}
        if origin:h.headers['Origin']=origin
        h.status=None;h.send_response=lambda s:setattr(h,'status',s);h.send_header=lambda *a:None;h.end_headers=lambda:None;h.do_POST();return h
    def test_valid_report_route(self):
        h=self.request(test_v2.ReportTests().payload());self.assertEqual(h.status,200);self.assertTrue(h.wfile.getvalue().startswith(b'PK'))
    def test_bad_token(self):self.assertEqual(self.request(test_v2.ReportTests().payload(),token='invalid').status,403)
    def test_foreign_origin(self):self.assertEqual(self.request(test_v2.ReportTests().payload(),origin='https://example.org').status,403)
    def test_bad_host(self):self.assertEqual(self.request(test_v2.ReportTests().payload(),host='example.org').status,403)
    def test_bad_payload(self):self.assertEqual(self.request({'kind':'brote24'}).status,400)
if __name__=='__main__':unittest.main()

