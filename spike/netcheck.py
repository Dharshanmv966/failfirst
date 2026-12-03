"""Check TLS connectivity without following redirects or using proxy credentials."""
from http.client import HTTPSConnection

HOSTS = ("github.com", "pypi.org", "files.pythonhosted.org")


def main():
    ok = True
    for host in HOSTS:
        connection = HTTPSConnection(host, timeout=10)
        try:
            connection.request("HEAD", "/")
            print(f"{host} HTTP {connection.getresponse().status}", flush=True)
        except OSError as exc:
            print(f"{host} {exc}", flush=True)
            ok = False
        finally:
            connection.close()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
