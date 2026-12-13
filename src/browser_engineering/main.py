import socket

class URL:

    # Divisione chirurgica dell URL nel costruttore
    # http://example.org/index.html
    #   ^         ^           ^
    # scheme     host        path

    def __init__(self, url):
        self.scheme, url = url.split("://", 1)
        # 'scheme' riceve "http" scartando "://" per massimo una volta
        # 'url' rimane con 'host' e 'path' da separare
        assert self.scheme == "http" # TEST: http (only scheme supported)
        if "/" not in url:
            url = url + "/" # example.org -> example.org/
            # questo per non inciampare in errore nello split successivo
        self.host, url = url.split("/", 1)
        # 'host' riceve example.org scartando "/" per massimo una volta
        # 'url' rimane con 'path' senza "/" iniziale
        self.path = "/" + url
        # 'path' riceve /index.html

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
        s.connect((self.host, 80))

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
        response_headers = {}
        while True:
            line = response.readline()
            if line == "\r\n": break
            header, value = line.split(":", 1)
            response_headers[header.casefold()] = value.strip()

        # .readline() scartano una linea alla volta, e dopo aver
        # salvato nelle tre variabili lo "status" della richiesta,
        # si analizza tutto il resto, quindi gli "headers", con un
        # loop che itera fino a che non incontra una linea vuota \r\n





def main():
    print("Hello world!")

if __name__ == "__main__":
    main()