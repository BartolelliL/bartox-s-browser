import os.path
import socket
import ssl
import sys


class URL:

    def __init__(self, url):
        """
        Divisione chirurgica dell URL nel costruttore
        http://example.org/index.html
          ^         ^           ^
        scheme     host        path
        """
        self.is_file = False
        self.data_type = ""

        self.scheme, url = url.split(":", 1)
        if self.scheme == "data":
            self.data_type, self.inline_html = url.split(",", 1)
            if self.data_type != "text/html":
                sys.exit("error: data_type of value not equal to text/html is not supported yet")
            # Controlla se lo scheme è data, e poi esegui un ulteriore split
            # alla virgola, se è text/html, allora chiama la funzione show()
        else:
            _, url = url.strip().split("//", 1)
            assert self.scheme in ["http", "https", "file"]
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


    def request(self):

        # Creazione 'socket' (3o/4o livello ISO/OSI)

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

        # Preparazione della richiesta

        headers = {
            "Host": self.host,
            "Connection": "close",
            "User-Agent": "Bartox's Browser",
        }

        request = "GET {path} HTTP/1.1\r\n".format(path=self.path)
        for k, v in headers.items():
            request += f"{k}: {v}\r\n"
        request += "\r\n"
        s.send(request.encode("utf-8")) # utf8 -> bytes, .send() accetta solo bytes

        # .makefile(...) avvolge la risposta del server in modalità "read",
        # la converte da "bytes" a "str", e istruisco la lettura dicendo
        # come avviene la "newline", quindi '\r\n'
        response = s.makefile("r", encoding="utf8", newline="\r\n")
        statusline = response.readline()

        # HTTP/1.1 200 OK
        #     ^     ^   ^
        #   HTTPv  Code Response Description

        # tri-sezionamento chirurgico della statusline completa
        version, status, explanation = statusline.split(" ", 2)

        # dopo la status line, vengono gli "headers"
        # Content-Type: text/html; charset=utf-8\r\n
        # Content-Length: 1256\r\n
        # Date: Sun, 13 Dec 2026 19:05:00 GMT\r\n
        # \r\n
        response_headers = {}
        while True:
            line = response.readline()
            if line == "\r\n": break
            header, value = line.split(":", 1)
            response_headers[header.lower()] = value.strip()

        # .readline() scartano una linea alla volta, e dopo aver
        # salvato nelle tre variabili lo "status" della richiesta,
        # si analizza tutto il resto, quindi gli "headers", con un
        # loop che itera fino a che non incontra una linea vuota \r\n

        # TEST: assicurarsi che non siano state mandate richieste malformate
        # assert "transfer-encoding" not in response_headers
        assert "content-encoding" not in response_headers

        # per ottenere i dati richiesti, si legge tutto dopo gli "headers"
        content = response.read()
        s.close()

        return content


def show(body):
    """
    Sezionamento chirurgico dell HTML
    """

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
    print(text, end="")


def load(url: URL):
    if url.scheme == "data":
        show(url.inline_html)
    elif url.is_file:
        try:
            with open(url.path, "r", encoding="utf8") as body:
                show(body.read())
        except OSError as err:
            sys.exit(f"error message file loading: {err}")
    else:
        show(url.request())


def main():
    url = " ".join(sys.argv[1:])
    if url == "":
        load(URL(f"file://{os.path.split(__file__)[0]}/test_default_file.html"))
    else:
        load(URL(url))

if __name__ == "__main__":
    main()
    # TODO: add tests ASAP
    # file:///path/goes/there (default blank, no args)
    # http://example.org/index.html
    # https://example.org/index.html
    # data:text/html,Hello world!
    # view-source:https://example.org/index.html

