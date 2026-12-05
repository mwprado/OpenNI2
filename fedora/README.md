# OpenNI2 no Fedora, com suporte à Orbbec Astra Pro

Pacote RPM do **OpenNI2** (árvore comunitária mantida pela Structure,
antiga Occipital) para Fedora, com um patch que faz o driver aberto
**PS1080** reconhecer o sensor de profundidade da **Orbbec Astra Pro**.

Este diretório vive no branch **`fedora`** de
[mwprado/OpenNI2](https://github.com/mwprado/OpenNI2), espelho de
[structureio/OpenNI2](https://github.com/structureio/OpenNI2) mantido para o
fonte continuar disponível. O `master` fica idêntico ao original; o branch
`fedora` acrescenta só o empacotamento (`fedora/` e `.copr/Makefile`), como o
branch `debian` faz para o Debian. O tarball do `Source0` vem do commit do
`master`, e as mudanças no código ficam nos patches deste diretório.

O Fedora não empacota o OpenNI2: só o OpenNI 1.x (`openni`) e o driver
Kinect para OpenNI2 (`libfreenect-openni`), que fica sem runtime para
carregá-lo. Este pacote preenche essa lacuna e usa o mesmo diretório de
drivers do `libfreenect-openni`, então o Kinect v1 também passa a funcionar.

Estado atual: **compila e passa nos testes de empacotamento; ainda não
testado com a câmera**.

## Arquitetura

```text
Aplicação (C++, Python "openni", OpenCV, ROS)
        |
        v
  libOpenNI2.so.0  <---  /etc/openni2/OpenNI.ini
        |
        v
  /usr/lib64/openni2/Drivers/
        |-- libPS1080.so   ---> PrimeSense, Xtion, Astra Pro (2bc5:0403
        |                        + câmera colorida UVC 2bc5:0501 pela V4L2)
        |-- libPSLink.so   ---> PrimeSense Capri
        |-- libOniFile.so  ---> gravações .oni
        `-- libFreenectDriver.so  (libfreenect-openni, Kinect v1)
```

A câmera colorida da Astra Pro (`2bc5:0501`) é uma webcam UVC comum, ligada
ao mesmo hub USB interno do sensor de profundidade. O patch 0008 faz o driver
PS1080 achá-la pelo sysfs e oferecê-la como o sensor de cor do próprio
dispositivo, lida pela V4L2. Assim o NiViewer2, o Python `openni` e o ROS
recebem cor e profundidade pelo mesmo `Device`.

| Variável | Efeito |
|---|---|
| `OPENNI2_UVC_COLOR=0` | Não usa a câmera UVC (só profundidade e IR) |
| `OPENNI2_UVC_COLOR=/dev/video2` | Usa esse nó em vez de procurar |

Modos de cor: RGB888 em todos os tamanhos e taxas que a câmera tem (lidos em
YUYV, sem compressão, quando a câmera oferece; senão em MJPEG) e YUYV como
vem da câmera. O padrão é RGB888 640×480 a 30 fps. Espelhamento, balanço de
branco automático, exposição automática, exposição (na unidade da câmera,
100 µs) e ganho são repassados à câmera. A sincronização de quadros entre
cor e profundidade não é possível com uma câmera separada, e o registro
profundidade→cor do firmware ainda precisa ser testado com a Astra Pro.

## Pacotes

| Pacote | Conteúdo |
| --- | --- |
| `openni2` | `libOpenNI2.so.0`, drivers PS1080/PSLink/OniFile, configuração em `/etc/openni2`, regra udev |
| `openni2-devel` | Cabeçalhos em `/usr/include/openni2`, `libopenni2.pc`, symlink `libOpenNI2.so` |
| `openni2-tools` | `NiViewer2`, `PS1080Console`, `PSLinkConsole` |

O binding Python `openni` (PyPI) carrega `libOpenNI2.so` pelo nome, então
precisa do `openni2-devel`.

## Patches

| Patch | O que faz |
| --- | --- |
| `0001-PS1080-recognise-the-Orbbec-Astra-Pro-depth-sensor-2.patch` | Acrescenta `2bc5:0403` à lista de aparelhos do driver PS1080 |
| `0002-Core-fall-back-to-a-system-wide-OpenNI.ini.patch` | Lê `/etc/openni2/OpenNI.ini` quando não há `OpenNI.ini` ao lado da biblioteca |
| `0003-Core-give-libOpenNI2-the-soname-libOpenNI2.so.0-on-L.patch` | Soname versionado, para separar runtime e `-devel` |
| `0004-PS1080-optional-depth-speckle-filter-automatic-for-O.patch` | Filtro de manchas de profundidade, automático para câmeras Orbbec |
| `0005-Build-against-the-system-libjpeg-instead-of-the-bund.patch` | Usa a libjpeg do sistema (`libjpeg-turbo`) em vez da cópia embutida |
| `0006-BuildSystem-let-distributions-build-executables-with.patch` | Tira o runpath `./` dos programas (`NO_LOCAL_RPATH=1`), que o `check-rpaths` do Fedora rejeita |
| `0007-NiViewer-scale-the-picture-to-the-window-on-reshape.patch` | O NiViewer2 centraliza e amplia a imagem na janela, mantendo a proporção, e o ponteiro vermelho acompanha o mouse (antes desenhava só num canto de 1280×1024) |
| `0008-PS1080-colour-stream-from-the-Orbbec-Astra-Pro-s-UVC.patch` | A câmera colorida UVC da Astra Pro aparece como o sensor de cor do dispositivo OpenNI2 |
| `0009-NiViewer-use-the-whole-screen-and-centre-the-picture.patch` | O NiViewer2 usa a largura toda de telas largas (16:9) e centraliza as imagens, também lado a lado |
| `0010-PS1080-prefer-the-Astra-Pro-s-UVC-camera-to-a-firmwa.patch` | Usa a câmera UVC mesmo quando o firmware diz ter um sensor de imagem próprio (que não manda imagem) |

### Por que o patch da Astra Pro é tão pequeno

O driver binário da Orbbec (`liborbbec.so`, do Astra SDK 2.1.3) é uma versão
modificada do mesmo driver PS1080. A comparação função por função mostrou
que, para o sensor de profundidade da Astra Pro, o protocolo de controle, os
endpoints USB (bulk 0x81/0x82/0x83) e o formato de profundidade (VGA, 11 bits
compactados) são os que o driver aberto já implementa. O que faltava era o
código USB da câmera.

### Filtro de manchas (speckles)

O driver da Orbbec remove, em cada quadro, pequenas ilhas de profundidade
(ruído nas bordas e em superfícies escuras ou brilhantes). O patch 0004 traz
uma implementação própria, escrita do zero, com o mesmo comportamento: pixels
vizinhos se agrupam quando os dois têm profundidade e diferem no máximo
`SpeckleMaxDiff`; grupos de até `SpeckleMaxSize` pixels são zerados. O
resultado é idêntico ao `cv::filterSpeckles` do OpenCV (testado em 12 casos
sintéticos) e custa cerca de 6 ms por quadro VGA.

Configuração em `/etc/openni2/PS1080.ini`, seção `[Depth]`:

| Opção | Valores |
| --- | --- |
| `SpeckleFilter` | 0 desligado, 1 ligado, 2 automático (padrão: ligado só para o fabricante USB `2bc5`) |
| `SpeckleMaxDiff` | 0 escolhe pela resolução (4 em 640 px de largura, 5 nas demais) |
| `SpeckleMaxSize` | 0 escolhe pela resolução (90 / 240 / 4000 em 320 / 640 / 1280 px) |

Aparelhos PrimeSense não são afetados no modo automático.

Ficam de fora recursos de outros modelos Orbbec (correção de distorção, D2C,
laser, ventoinha, linha Gemini).

## Regra udev

`60-openni2.rules` usa `TAG+="uaccess"`: o usuário logado recebe acesso aos
sensores, sem o modo `0666` das regras originais.

## Build local

```bash
git clone -b fedora https://github.com/mwprado/OpenNI2.git
cd OpenNI2
make -f .copr/Makefile srpm              # SRPM em fedora/srpm/
sudo dnf builddep fedora/srpm/openni2-*.src.rpm
rpmbuild --rebuild fedora/srpm/openni2-*.src.rpm
```

O `%check` confere o soname, a presença de `2bc5:0403` no driver, o filtro de
manchas, o `Repository` gravado em `/etc/openni2/OpenNI.ini` e inicializa o
OpenNI2 a partir de um diretório de drivers absoluto.

## COPR

Pacote SCM com o método **make srpm**:

| Campo | Valor |
| --- | --- |
| Clone URL | `https://github.com/mwprado/OpenNI2` |
| Committish | `fedora` |
| Subdirectory | (vazio) |
| Spec File | `/fedora/openni2.spec` |
| Build SRPM with | `make srpm` |

Chroots: `fedora-45-x86_64` (e `fedora-44-x86_64`, se quiser). O
`.copr/Makefile` instala o `rpm-build` na chroot de SRPM e deixa o `rpmbuild`
baixar o tarball do `Source0`.

## Instalação

Com o repositório COPR habilitado:

```bash
sudo dnf install openni2 openni2-tools
```

No Silverblue:

```bash
sudo rpm-ostree install openni2 openni2-tools
systemctl reboot
```

Reconecte a câmera depois da instalação, para a regra udev valer.

## Teste com a Astra Pro

```bash
lsusb | grep -i 2bc5          # 2bc5:0403 = profundidade, 2bc5:0501 = cor
NiViewer2                     # profundidade, cor e IR
```

No NiViewer2: `7` põe profundidade e cor lado a lado (o padrão), `8` e `9`
sobrepõem a profundidade à cor, `=` mostra só a cor, `m` espelha, `i` liga o
registro profundidade→cor do firmware, `a`/`q` ligam e desligam exposição e
balanço de branco automáticos, `e`/`E` e `g`/`G` mudam exposição e ganho, e
`?` mostra a ajuda.

Se o NiViewer2 abrir a câmera mas a profundidade vier vazia ou errada, a
suspeita é a versão do firmware: o driver da Orbbec trata versões principais
acima de 5 de forma diferente do driver aberto.

## Bibliotecas do Fedora

O código original traz cópias de bibliotecas em `ThirdParty/`. O pacote apaga
essas cópias no `%prep` e usa as do Fedora:

| Cópia embutida | Substituída por |
| --- | --- |
| `ThirdParty/LibJPEG` (libjpeg 6b) | `libjpeg-turbo` (patch 0005) |
| `ThirdParty/GL/GL` (gl.h, glext.h, glut.h) e DLLs do GLUT | `mesa-libGL-devel` e `freeglut-devel` |

Fica só o `glh` (`ThirdParty/GL/glh`), cabeçalhos auxiliares usados pelo
NiViewer2 que o Fedora não empacota; o `openni2-tools` declara
`Provides: bundled(glh)`.

## Licença

| Pacote | Licença |
| --- | --- |
| `openni2`, `openni2-devel` | Apache-2.0 |
| `openni2-tools` | Apache-2.0 AND BSD-3-Clause (glh) |

As bibliotecas do Fedora usadas são ligadas dinamicamente e têm licenças
permissivas compatíveis (a `libjpeg-turbo` é Zlib, BSD-3-Clause, MIT e IJG);
por isso não entram no campo `License` deste pacote.
