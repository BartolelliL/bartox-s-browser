import socket
import ssl


class URL:

    # Divisione chirurgica dell URL nel costruttore
    # http://example.org/index.html
    #   ^         ^           ^
    # scheme     host        path

    def __init__(self, url):

        # 'scheme' riceve "http" scartando "://" per massimo una volta
        # 'url' rimane con 'host' e 'path' da separare
        self.scheme, url = url.split("://", 1)

        # http & https
        assert self.scheme in ["http", "https"]
        if self.scheme == "http":
            self.port = 80
        elif self.scheme == "https":
            self.port = 443


        if "/" not in url:
            # questo per non inciampare in errore nello split successivo
            url = url + "/" # example.org -> example.org/

        # 'host' riceve example.org scartando "/" per massimo una volta
        # 'url' rimane con 'path' senza "/" iniziale
        self.host, url = url.split("/", 1)

        # controllo delle porte nell URL
        if ":" in self.host:
            self.host, port = self.host.split(":", 1)
            self.port = int(port)

        # 'path' riceve /index.html
        self.path = "/" + url


    def request(self):

        # Creazione 'socket' (4o livello ISO/OSI)

        s = socket.socket(
            # 'address family' dice che tipo di indirizzi usare per comunicare e trovare l'host
            family=socket.AF_INET, # IPv4
            # 'type' dice il tipo di conversazione che avviene tra i due host
            type=socket.SOCK_STREAM, # stream bidirezionale ordinato e senza perdite
            # 'protocol' dice il protocollo
            proto=socket.IPPROTO_TCP, # TCP
        )
        s.connect((self.host, self.port))

        # TSL
        if self.scheme == "https":
            ctx = ssl.create_default_context()
            s = ctx.wrap_socket(s, server_hostname=self.host)

        # Preparazione della richiesta

        # \r\n è stato sostituito da \n per il controllo tradizionale sulle stringhe
        # ma è rimasto lo stesso per i protocolli http, dove \r riporta
        # il cursore all'inizio, e \n alla riga successiva

        # .format(...) riempie le {}
        request = "GET {path} HTTP/1.0\r\n".format(path=self.path)
        request += "Host: {host}\r\n".format(host=self.host)
        request += "\r\n"
        s.send(request.encode("utf-8")) # utf8 -> bytes, .send() accetta solo bytes

        # .makefile(...) avvolge la risposta del server in modalità "read",
        # la converte da "bytes" a "str", e istruisco la lettura dicendo
        # come avviene la "newline", quindi '\r\n'
        response = s.makefile("r", encoding="utf8", newline="\r\n")
        statusline = response.readline()

        # HTTP/1.0 200 OK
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
        assert "transfer-encoding" not in response_headers
        assert "content-encoding" not in response_headers

        # per ottenere i dati richiesti, si legge tutto dopo gli "headers"
        content = response.read()
        s.close()

        return content


def show(body):
    """
    Sezionamento chirurgico dell HTML

    esegue il 'print()' dei contenuti fuori dalle <> tag HTML
    """
    in_tag = False
    for c in body:
        if c == "<":
            in_tag = True
        elif c == ">":
            in_tag = False
        elif not in_tag:
            print(c, end="")


def load(url: URL):
    body = url.request()
    show(body)


def main():
    import sys
    load(URL(sys.argv[1]))

if __name__ == "__main__":
    main()