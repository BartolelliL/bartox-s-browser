from gzip import decompress
import os.path
import socket
import ssl
import sys
import time


class URL:

    sockets = {}
    cache = {}

    def __init__(self, url):
        """
        Divisione chirurgica dell URL nel costruttore
        http://example.org/index.html
          ^         ^           ^
        scheme     host        path
        """

        # General
        self.scheme = ""

        # file:///path/goes/there (default blank, no args)
        self.is_file = False
        self.path = ""

        # http[s]://example.org/index.html
        self.host = ""
        self.port = 0

        # data:text/html,Hello world!
        self.data_type = ""
        self.inline_html = ""

        # view-source:http[s]://example.org/index.html
        self.is_view_source = False

        self.scheme, url = url.split(":", 1)
        assert self.scheme in ["http", "https", "file", "data", "view-source"]

        if self.scheme == "view-source":
            self.is_view_source = True
            self.scheme, url = url.split(":", 1)
            assert self.scheme in ["http", "https"]

        if self.scheme == "data":
            self.data_type, self.inline_html = url.split(",", 1)
            if self.data_type != "text/html":
                sys.exit("error: data_type of value not equal to text/html is not supported yet")
        else:
            _, url = url.strip().split("//", 1)

            if self.scheme == "http":
                self.port = 80
            elif self.scheme == "https":
                self.port = 443
            elif self.scheme == "file":
                self.is_file = True
                self.path = url

            if not self.is_file:
                if "/" not in url:
                    url = url + "/"

                # 'host' riceve example.org
                self.host, url = url.split("/", 1)
                if ":" in self.host: # controllo delle porte nell URL
                    self.host, port = self.host.split(":", 1)
                    self.port = int(port)

                # 'path' riceve /index.html
                self.path = "/" + url


    def request(self, redirect_count = 0):

        # Cache
        cache_keys = (self.scheme, self.host, self.port, self.path)
        if cache_keys in URL.cache:
            if time.time() < URL.cache[cache_keys][0]:
                return URL.cache[cache_keys][1]

        # Creazione 'socket' (3o/4o livello ISO/OSI)

        # tuple per riutilizzare i socket che coincidono con
        # scheme, host, port
        key = (self.scheme, self.host, self.port)

        if key in URL.sockets:
            s = URL.sockets[key]
        else:
            s = socket.socket(
                # 'address family' dice che tipo di indirizzi usare per comunicare e trovare l'host
                family=socket.AF_INET, # IPv4
                # 'type' dice il tipo di conversazione che avviene tra i due host
                type=socket.SOCK_STREAM, # stream bidirezionale ordinato e senza perdite
                # 'protocol' dice il protocollo
                proto=socket.IPPROTO_TCP, # TCP
            )
            s.connect((self.host, self.port))
            
            # TLS
            if self.scheme == "https":
                ctx = ssl.create_default_context()
                s = ctx.wrap_socket(s, server_hostname=self.host)
            
            URL.sockets[key] = s

        # Preparazione della richiesta

        headers = {
            "Host": self.host,
            "Connection": "keep-alive",
            "User-Agent": "Bartox's Browser",
            "Accept-Encoding": "gzip",
        }

        request = f"GET {self.path} HTTP/1.1\r\n"
        for k, v in headers.items():
            request += f"{k}: {v}\r\n"
        request += "\r\n"
        s.send(request.encode("utf-8"))

        # 'response' è costituita da:
        # 1. statusline (HTTP/1.1 200 OK)
        # 2. headers (Content-Type: text/html; charset=utf-8)
        # 3. body (<!DOCTYPE html><head><title>title...)
        response = s.makefile("rb")
        statusline = response.readline().decode("utf-8")
        version, status, explanation = statusline.split(" ", 2)
        response_headers = {}
        while True:
            line = response.readline().decode("utf-8")
            if line == "\r\n": break
            header, value = line.split(":", 1)
            response_headers[header.lower()] = value.strip()

        global body
        if "content-length" in response_headers:
            body = response.read(int(response_headers["content-length"]))
        elif response_headers["transfer-encoding"] == "chunked":
            response_bytes_accumulator = b""
            while True:
                response_raw_bytes = int(response.readline(), 16)
                response_bytes_accumulator += response.read(response_raw_bytes)
                response.read(2)
                if response_raw_bytes == 0: break
            body = response_bytes_accumulator

        if "content-encoding" in response_headers and response_headers["content-encoding"] == "gzip":
            body = decompress(body)

        content = body.decode("utf-8")

        response.close()
        if response_headers.get("connection", "").lower() == "close":
            s.close()
            del URL.sockets[key]

        # Cache
        cache_control = response_headers.get("cache-control", "").lower()

        if int(status) in [200, 404] and cache_control.split("=", 1)[0] == "max-age":
            try:
                cache_expires_at = int(cache_control.split("=", 1)[1]) + time.time()
                URL.cache[cache_keys] = (cache_expires_at, content)
            except ValueError: pass

        # Redirect
        if int(status) in range(300, 400):
            redirect_count += 1
            if redirect_count >= 7:
                raise RuntimeError("Too many redirects")

            try:
                location = response_headers["location"]
            except KeyError:
                raise RuntimeError("No location provided in the headers")

            if location[0] == "/":
                redirect = URL(self.scheme + "://" + self.host + ":" + str(self.port) + response_headers["location"]).request(redirect_count=redirect_count)
                return redirect
            else:
                redirect = URL(location).request(redirect_count=redirect_count)
                return redirect

        return content


def show(body, html_formatting = True):
    """
    Sezionamento chirurgico del body
    """

    if not html_formatting:
        return body

    in_tag = False
    text = ""
    for c in body:
        if c == "<":
            in_tag = True
        elif c == ">":
            in_tag = False
        elif not in_tag:
            text = text + c

    text = text.replace("&lt;", "<").replace("&gt;", ">")
    return text


def load(url: URL):
    if url.scheme == "data":
        print(show(url.inline_html), end="")
    elif url.is_file:
        try:
            with open(url.path, "r", encoding="utf8") as body:
                print(show(body.read()), end="")
        except OSError as err:
            sys.exit(f"error message file loading: {err}")
    elif url.is_view_source:
        print(show(url.request(), html_formatting=False), end="")
    else:
        print(show(url.request()), end="")


def main():
    url = " ".join(sys.argv[1:])
    if url == "":
        load(URL(f"file://{os.path.dirname(__file__)}/test_default_file.html"))
    else:
        load(URL(url))

if __name__ == "__main__":
    main()

