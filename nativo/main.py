"""Comeco do app nativo do Android (Python + SDL, sem navegador). Se der erro, mostra na tela."""
import traceback


def mostrar_erro(txt):
    import pygame
    pygame.init()
    tela = pygame.display.get_surface() or pygame.display.set_mode((1280, 720), pygame.SCALED | pygame.FULLSCREEN)
    f = pygame.font.Font(None, 28)
    linhas = ["O JOGO DEU ERRO. Tire uma foto desta tela e mande para o Claude:", ""]
    for ln in txt.splitlines()[-18:]:
        linhas += [ln[i:i + 100] for i in range(0, len(ln), 100)] or [""]
    rel = pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
        tela.fill((60, 8, 8))
        for i, ln in enumerate(linhas[:23]):
            tela.blit(f.render(ln, True, (255, 240, 230)), (24, 16 + i * 30))
        pygame.display.flip()
        rel.tick(15)


try:
    print("NATIVO: comecando")
    import jogo
    print("NATIVO: jogo carregado")
    _passo = jogo.Jogo.passo
    _n = [0]

    def _conta(self):
        _passo(self)
        _n[0] += 1
        if _n[0] in (1, 60) or _n[0] % 60 == 0:
            print("NATIVO: quadro", _n[0], self.estado, round(self.relogio.get_fps(), 1), "fps",
                  (round(self.p.x), round(self.p.y)) if self.__dict__.get("p") else "")

    jogo.Jogo.passo = _conta
    jogo.main()
except SystemExit:
    raise
except BaseException:
    _t = traceback.format_exc()
    print("NATIVO: ERRO\n" + _t)
    mostrar_erro(_t)
