"""Versao do COMPUTADOR (Windows, .exe). Sem navegador."""
import os
import sys

if "--teste-nuvem" in sys.argv:  # so para o teste na nuvem: sem internet e sem tela, joga um pouco e sai
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    import online
    online.Online.chamar = lambda s, f, a, q: q(False, "teste")
    import pygame
    _sm = pygame.display.set_mode
    pygame.display.set_mode = lambda t, f=0: _sm(t)
    import config
    import jogo
    j = jogo.Jogo()
    j.grupo.ligado = False

    def evento(tipo, **a):
        pygame.event.post(pygame.event.Event(tipo, **a))
        j.passo()

    j.passo()
    for c in "TestePC":
        evento(pygame.KEYDOWN, key=ord(c.lower()), unicode=c)
    evento(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r")
    assert j.estado == "menu", j.estado
    j.estado, j.nome_novo, j.apagar_qual = "mundos", "Teste", None
    evento(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r")
    for _ in range(20000):
        j.passo()
        if j.estado == "jogo":
            break
    assert j.estado == "jogo", j.estado
    for _ in range(60):
        j.passo()
    assert not j.toque
    j.salvar()
    j2 = jogo.Jogo()
    assert j2.nick() == "TestePC" and len(j2.listar_mundos()) == 1
    with open(os.path.join(config.HERE, "teste_ok.txt"), "w") as f:
        f.write("ok " + config.HERE)
    sys.exit(0)

import jogo  # noqa: E402

jogo.main()
