import os
import re
import random
import sqlite3
import logging
import unicodedata
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatType
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("icarus")

TOKEN = os.getenv("BOT_TOKEN", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "troque-este-segredo-no-render")
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
WEBHOOK_PATH = f"/telegram/{WEBHOOK_SECRET}"
DB_PATH = os.getenv("DB_PATH", "icarus.sqlite3")

bot_app = Application.builder().token(TOKEN).build() if TOKEN else None

# Banco de palavras e enigmas. O sorteio não repete até esgotar cada banco.
WORDS = [
("Harry Potter", ["É uma saga de fantasia.", "A história tem uma escola de magia.", "O protagonista tem uma cicatriz na testa."]),
("Stranger Things", ["É uma série de suspense.", "Existe um lugar chamado Mundo Invertido.", "Onze é uma das personagens centrais."]),
("Justin Bieber", ["É um cantor canadense.", "Começou a carreira ainda adolescente.", "Um dos primeiros hits foi Baby."]),
("Rihanna", ["É uma cantora de Barbados.", "Também é empresária de beleza.", "Cantou Umbrella."]),
("Shrek", ["É uma animação de comédia.", "O protagonista vive em um pântano.", "Seu melhor amigo é um Burro falante."]),
("Frozen", ["É uma animação musical da Disney.", "A história acompanha duas irmãs.", "Uma delas canta Let It Go."]),
("Homem-Aranha", ["É um super-herói.", "Consegue escalar paredes.", "Peter Parker é uma de suas identidades."]),
("Barbie", ["É uma personagem muito famosa.", "Tem filmes e várias profissões.", "É uma boneca associada à cor rosa."]),
("Titanic", ["É um filme romântico e dramático.", "A história envolve um navio famoso.", "Os protagonistas são Jack e Rose."]),
("Wandinha", ["É uma série de comédia e mistério.", "A personagem estuda em Nunca Mais.", "Ela faz parte da Família Addams."]),
("The Walking Dead", ["É uma série de sobrevivência.", "O mundo está cheio de zumbis.", "Rick Grimes é um personagem central."]),
("Velozes e Furiosos", ["É uma franquia de ação.", "Carros e corridas são importantes.", "Dominic Toretto fala muito sobre família."]),
("Bob Esponja", ["É um desenho animado.", "O personagem mora no fundo do mar.", "Vive em um abacaxi na Fenda do Biquíni."]),
("Toy Story", ["É uma animação da Pixar.", "Os personagens principais são brinquedos.", "Woody e Buzz são protagonistas."]),
("Divertida Mente", ["É uma animação sobre sentimentos.", "A história se passa na mente de uma menina.", "Alegria e Tristeza são personagens."]),
("Beyoncé", ["É uma cantora americana.", "Fez parte do Destiny's Child.", "Cantou Single Ladies."]),
("Taylor Swift", ["É uma cantora e compositora.", "Sua turnê ficou conhecida como The Eras Tour.", "Seus fãs são chamados Swifties."]),
("Zayn Malik", ["É um cantor britânico.", "Já fez parte de uma boy band.", "Foi integrante do One Direction."]),
("The Weeknd", ["É um cantor canadense.", "Tem uma música chamada Blinding Lights.", "Seu nome artístico começa com The."]),
("Anitta", ["É uma cantora brasileira.", "Ficou conhecida com Show das Poderosas.", "Cantou Envolver."]),
("Minecraft", ["É um videogame de construção.", "O mundo é formado por blocos.", "Um inimigo famoso é o Creeper."]),
("Sonic", ["É um personagem de videogame.", "É conhecido pela velocidade.", "É um ouriço azul."]),
("O Rei Leão", ["É uma animação da Disney.", "A história se passa na savana.", "O protagonista é Simba."]),
("Procurando Nemo", ["É uma animação no oceano.", "Um peixe-palhaço desaparece.", "Dory ajuda na busca."]),
("Chaves", ["É uma série mexicana de comédia.", "Grande parte acontece em uma vila.", "O personagem principal tem um barril."]),
("La Casa de Papel", ["É uma série sobre um assalto.", "Os assaltantes usam macacões vermelhos.", "O líder do plano é chamado Professor."]),
("Bridgerton", ["É uma série de época.", "Acompanha famílias da alta sociedade.", "Uma colunista misteriosa é Lady Whistledown."]),
("Crepúsculo", ["É uma saga sobrenatural.", "Tem vampiros e lobisomens.", "Bella e Edward são personagens centrais."]),
("Meu Malvado Favorito", ["É uma animação de comédia.", "Tem pequenos ajudantes amarelos.", "Gru é o personagem principal."]),
("Pikachu", ["É um personagem de anime e jogos.", "É amigo de Ash.", "É amarelo e solta eletricidade."]),
("Naruto", ["É um anime japonês.", "O protagonista é um ninja.", "Ele sonha em ser Hokage."]),
("Avenida Brasil", ["É uma novela brasileira.", "Tem uma rivalidade entre Nina e Carminha.", "Parte da história se passa no lixão."]),
("Friends", ["É uma série de comédia.", "Acompanha seis amigos em Nova York.", "Ross, Rachel, Monica, Chandler, Joey e Phoebe."]),
("Game of Thrones", ["É uma série de fantasia medieval.", "Há disputas por um trono.", "Dragões e casas nobres fazem parte."]),
("Grey's Anatomy", ["É uma série de drama médico.", "A história acontece em um hospital.", "Meredith Grey é a protagonista."]),
("Round 6", ["É uma série sul-coreana.", "Participantes enfrentam jogos perigosos.", "Tem uma boneca no jogo batatinha frita 1, 2, 3."]),
("Moana", ["É uma animação da Disney.", "A protagonista atravessa o oceano.", "Maui é um semideus que a acompanha."]),
("Encanto", ["É uma animação da Disney.", "Acompanha a família Madrigal.", "Mirabel não tem um dom mágico."]),
("Madagascar", ["É uma animação sobre animais.", "Os personagens saem de um zoológico.", "Alex é um leão e Marty uma zebra."]),
("Wicked", ["É um musical adaptado para o cinema.", "A história se passa no mundo de Oz.", "Tem Elphaba e Glinda."]),
("Dua Lipa", ["É uma cantora britânica.", "Tem músicas como Levitating.", "Seu nome tem duas palavras."]),
("Shakira", ["É uma cantora colombiana.", "É conhecida por dançar.", "Cantou Hips Don't Lie."]),
("Bruno Mars", ["É um cantor americano.", "Tem hits como Just the Way You Are.", "Também canta Uptown Funk."]),
("Lady Gaga", ["É uma cantora e atriz.", "Tem um hit chamado Bad Romance.", "Atuou em Nasce Uma Estrela."]),
("Ed Sheeran", ["É um cantor britânico.", "Toca violão em muitos shows.", "Cantou Shape of You."]),
("One Direction", ["É uma boy band britânica.", "Começou com cinco integrantes.", "Harry, Zayn, Niall, Liam e Louis."]),
("Peppa Pig", ["É um desenho infantil.", "A personagem principal é um animal.", "É uma porquinha cor-de-rosa."]),
("Tom e Jerry", ["É um desenho clássico.", "Um personagem vive perseguindo o outro.", "É um gato e um rato."]),
("As Meninas Superpoderosas", ["É um desenho animado.", "As protagonistas têm superpoderes.", "Florzinha, Lindinha e Docinho."]),
("Dragon Ball", ["É um anime de luta.", "O protagonista é Goku.", "As esferas realizam desejos."]),
("The Last of Us", ["É uma série e videogame.", "O mundo foi devastado por uma infecção.", "Joel e Ellie viajam juntos."]),
("O Diabo Veste Prada", ["É um filme sobre moda.", "A chefe é Miranda Priestly.", "Andy trabalha em uma revista."]),
("Jurassic Park", ["É uma franquia de aventura.", "Um parque tem criaturas pré-históricas.", "Dinossauros voltam à vida."]),
("Matrix", ["É ficção científica.", "A realidade não é o que parece.", "Neo escolhe entre duas pílulas."]),
("Avatar", ["É ficção científica.", "A história se passa em Pandora.", "Os habitantes azuis são os Na'vi."]),
("A Pequena Sereia", ["É uma animação da Disney.", "A protagonista vive no fundo do mar.", "Ariel quer conhecer a superfície."]),
("Aladdin", ["É uma animação da Disney.", "Um jovem encontra uma lâmpada mágica.", "O Gênio concede desejos."]),
("Mulan", ["É inspirada em uma lenda chinesa.", "A protagonista se disfarça para entrar no exército.", "Ela protege sua família e seu país."]),
("Enrolados", ["É um conto de fadas.", "A protagonista tem cabelos muito compridos.", "Rapunzel conhece Flynn Rider."]),
("A Bela e a Fera", ["É um clássico da Disney.", "Uma jovem vai morar em um castelo.", "Uma rosa encantada está ligada à maldição."]),
("Monstros S.A.", ["É uma animação da Pixar.", "Monstros trabalham assustando crianças.", "Sulley e Mike são a dupla principal."]),
("Up: Altas Aventuras", ["É uma animação da Pixar.", "Um senhor viaja com uma casa.", "A casa voa com balões."]),
("Ratatouille", ["É uma animação da Pixar.", "A história se passa em Paris.", "Um ratinho sonha em ser chef."]),
("Carros", ["É uma animação da Pixar.", "Os personagens são veículos.", "Relâmpago McQueen é o protagonista."]),
("Coraline", ["É uma fantasia sombria.", "Uma menina encontra uma porta secreta.", "A Outra Mãe tem botões no lugar dos olhos."]),
("A Era do Gelo", ["É uma franquia de animação.", "Acompanha animais pré-históricos.", "Sid, Manny e Diego formam o grupo."]),
("Kung Fu Panda", ["É uma animação de artes marciais.", "O protagonista é um panda.", "Po se torna o Dragão Guerreiro."]),
("Como Treinar o Seu Dragão", ["É uma franquia de animação.", "Um jovem faz amizade com um dragão.", "Soluço e Banguela são inseparáveis."]),
("One Piece", ["É um anime de piratas.", "O protagonista procura um tesouro lendário.", "Luffy quer ser o Rei dos Piratas."]),
("Death Note", ["É um anime de suspense.", "Um caderno tem poder sobrenatural.", "Light Yagami encontra o caderno."]),
("Euphoria", ["É uma série dramática.", "Acompanha jovens e seus conflitos.", "Zendaya interpreta Rue."]),
("Breaking Bad", ["É uma série de drama criminal.", "Um professor de química entra no crime.", "Walter White é conhecido como Heisenberg."]),
("The Vampire Diaries", ["É uma série sobrenatural.", "Há vampiros e triângulos amorosos.", "Elena, Stefan e Damon são centrais."]),
("Pretty Little Liars", ["É uma série de mistério.", "Um grupo recebe mensagens ameaçadoras.", "A identidade de A é um mistério."]),
("Gossip Girl", ["É uma série sobre jovens ricos.", "Uma pessoa anônima espalha segredos.", "Serena e Blair são personagens centrais."]),
("The Office", ["É uma série de comédia.", "A história se passa em um escritório.", "Michael Scott é o gerente."]),
("Emily em Paris", ["É uma comédia romântica.", "Uma americana vai trabalhar na França.", "Emily Cooper vive em Paris."]),
("As Branquelas", ["É um filme de comédia.", "Dois agentes se disfarçam de socialites.", "Os irmãos Wilson viram as irmãs Wilson."]),
("Meninas Malvadas", ["É uma comédia adolescente.", "Um grupo popular domina a escola.", "Regina George lidera as Poderosas."]),
("Jogos Vorazes", ["É uma saga distópica.", "Jovens são escolhidos para uma competição.", "Katniss Everdeen é a garota em chamas."]),
("Piratas do Caribe", ["É uma franquia de aventura.", "A história envolve navios e maldições.", "Jack Sparrow é um capitão excêntrico."]),
("Deadpool", ["É um filme de super-herói com humor ácido.", "O protagonista quebra a quarta parede.", "Wade Wilson usa um uniforme vermelho."]),
("Michael Jackson", ["É conhecido como Rei do Pop.", "Seu passo famoso é o moonwalk.", "Cantou Billie Jean e Thriller."]),
("Adele", ["É uma cantora britânica.", "É conhecida por baladas poderosas.", "Cantou Someone Like You e Hello."]),
("Billie Eilish", ["É uma cantora americana.", "Tem estilo musical alternativo.", "Cantou Bad Guy."]),
("Ariana Grande", ["É uma cantora americana.", "Começou em uma série juvenil.", "Tem músicas como 7 rings."]),
("Madonna", ["É conhecida como Rainha do Pop.", "Tem carreira de várias décadas.", "Cantou Like a Prayer e Vogue."]),
("Rita Lee", ["Foi uma cantora brasileira.", "Fez parte dos Mutantes.", "É chamada Rainha do Rock Brasileiro."]),
("Ivete Sangalo", ["É uma cantora brasileira.", "É associada ao Carnaval da Bahia.", "Cantou Festa e Sorte Grande."]),
("Ludmilla", ["É uma cantora brasileira.", "Transita entre funk, pop e pagode.", "Cantou Maldivas e Cheguei."]),
("Luísa Sonza", ["É uma cantora brasileira.", "Começou publicando covers.", "Lançou Escândalo Íntimo."]),
("Pabllo Vittar", ["É uma cantora e drag performer.", "Tem hits de pop e funk.", "Cantou K.O. e Amor de Que."]),
("Marília Mendonça", ["Foi uma cantora brasileira.", "Era um dos grandes nomes do sertanejo.", "Ficou conhecida como Rainha da Sofrência."]),
("BTS", ["É um grupo musical sul-coreano.", "Tem fãs chamados ARMY.", "Lançou Dynamite e Butter."]),
("Blackpink", ["É um grupo feminino sul-coreano.", "Tem quatro integrantes.", "Jisoo, Jennie, Rosé e Lisa."]),
("Coldplay", ["É uma banda britânica.", "Tem músicas como Yellow e Viva la Vida.", "Chris Martin é o vocalista."]),
("Neymar", ["É um jogador de futebol brasileiro.", "Já jogou no Barcelona e no PSG.", "É conhecido pela camisa 10."]),
("Cristiano Ronaldo", ["É um jogador português.", "É conhecido pela sigla CR7.", "Jogou no Real Madrid e Manchester United."]),
("Lionel Messi", ["É um jogador argentino.", "Ganhou a Copa do Mundo de 2022.", "É frequentemente chamado de Pulga."]),
("Pizza", ["É uma comida muito popular.", "Pode ter muitos sabores.", "É feita com massa redonda e assada."]),
("Girafa", ["É um animal africano.", "É herbívora.", "É conhecida pelo pescoço comprido."]),
("Dentista", ["É uma profissão da saúde.", "Cuida da saúde bucal.", "Trata dos dentes."]),
("Micro-ondas", ["É um eletrodoméstico.", "É usado para aquecer alimentos.", "Muitos modelos têm prato giratório."]),
("Golfinho", ["É um animal marinho.", "É conhecido por sua inteligência.", "Usa sons para se orientar."]),
("Chocolate", ["É um doce muito popular.", "Pode ser ao leite, branco ou amargo.", "É feito a partir do cacau."]),
("Cinderela", ["É um conto de fadas.", "A personagem vai a um baile.", "Ela perde um sapatinho de cristal."]),
("Fone de ouvido", ["É um acessório eletrônico.", "Pode ser com fio ou sem fio.", "Permite ouvir áudio individualmente."]),
("Ventilador", ["É um eletrodoméstico.", "Ajuda a movimentar o ar.", "Tem hélices que giram."]),
("Liquidificador", ["É um eletrodoméstico de cozinha.", "Mistura e tritura alimentos.", "Tem um copo com lâminas."]),
("Guarda-chuva", ["É usado em dias chuvosos.", "Pode abrir e fechar.", "Protege da chuva."]),
("Mochila", ["É um acessório para carregar coisas.", "Tem alças para os ombros.", "Estudantes usam para levar materiais."]),
("Bicicleta", ["É um meio de transporte.", "Normalmente tem duas rodas.", "Anda com pedaladas."]),
("Abacaxi", ["É uma fruta tropical.", "Tem casca áspera e coroa de folhas.", "Tem sabor doce e ácido."]),
("Morango", ["É uma fruta vermelha.", "Tem pequenas sementes na parte de fora.", "É muito usado em sobremesas."]),
("Açaí", ["É popular no Brasil.", "É servido gelado com acompanhamentos.", "É feito de um fruto roxo amazônico."]),
("Coxinha", ["É um salgado brasileiro.", "Tem massa e recheio.", "Geralmente tem formato de gota e frango."]),
("Brigadeiro", ["É um doce brasileiro.", "Leva leite condensado e chocolate.", "É enrolado em granulado."]),
("Sushi", ["É um prato japonês.", "Pode levar arroz e peixe.", "É servido em pequenas porções."]),
("Capivara", ["É um animal sul-americano.", "Gosta de ficar perto da água.", "É o maior roedor do mundo."]),
("Pinguim", ["É uma ave que não voa.", "Nada muito bem.", "Anda de forma engraçada."]),
("Polvo", ["É um animal marinho.", "É conhecido por sua inteligência.", "Possui oito braços."]),
("Coruja", ["É uma ave.", "Costuma ser associada à sabedoria.", "Tem olhos grandes voltados para a frente."]),
("Canguru", ["É um animal da Austrália.", "Se locomove dando saltos.", "A fêmea carrega o filhote em uma bolsa."]),
("Astronauta", ["É uma profissão ligada ao espaço.", "Precisa de treinamento especial.", "Viaja para fora da Terra."]),
("Veterinário", ["É uma profissão da saúde.", "Cuida de animais.", "Pode atender cães e gatos."]),
("Bombeiro", ["É uma profissão de emergência.", "Atua em incêndios e resgates.", "Usa caminhão e mangueira."]),
("Arquiteto", ["É uma profissão ligada a projetos.", "Planeja espaços e construções.", "Desenha plantas de casas e edifícios."]),
("Fotógrafo", ["É uma profissão artística.", "Registra momentos e imagens.", "Trabalha com câmera."]),
]

EMOJIS = [
("Titanic", "🚢❤️🧊", ["É um filme romântico.", "A história envolve um navio.", "Jack e Rose são os protagonistas."]),
("Harry Potter", "⚡🧙‍♂️🏰", ["É uma saga de fantasia.", "Há uma escola de magia.", "O protagonista tem uma cicatriz."]),
("Frozen", "❄️👭👑", ["É uma animação musical.", "A história acompanha duas irmãs.", "Elsa e Anna."]),
("Homem-Aranha", "🕷️🕸️🧑", ["É um super-herói.", "Ele lança teias.", "Peter Parker."]),
("O Rei Leão", "🦁👑🌅", ["É uma animação.", "A história se passa na savana.", "Simba."]),
("Bob Esponja", "🧽🍍🌊", ["É um desenho.", "O personagem mora no mar.", "Fenda do Biquíni."]),
("Barbie", "👱‍♀️💖🏠", ["É uma personagem famosa.", "Tem um mundo cor-de-rosa.", "É uma boneca."]),
("Stranger Things", "🚲👾🔦", ["É uma série de suspense.", "Há um mundo paralelo.", "Onze."]),
("Shrek", "🟢👹🫏", ["É uma animação.", "O personagem principal é um ogro.", "Burro falante."]),
("Velozes e Furiosos", "🚗💨🏁", ["É uma franquia de ação.", "Tem carros e corridas.", "Dominic Toretto e sua família."]),
("Rihanna", "☂️💎🎤", ["É uma cantora.", "Tem um hit com objeto de chuva.", "Umbrella."]),
("Taylor Swift", "🧣🕛🎤", ["É uma cantora.", "Fez a The Eras Tour.", "Swifties."]),
("Minecraft", "🟩⛏️🧱", ["É um videogame.", "O cenário é feito de blocos.", "Creeper."]),
("Divertida Mente", "🧠😊😡", ["É uma animação.", "Fala sobre sentimentos.", "Alegria e Tristeza."]),
("Procurando Nemo", "🐠🌊🔎", ["É uma animação.", "Um peixe está desaparecido.", "Dory ajuda na busca."]),
("Dua Lipa", "🎤💃✨", ["É uma cantora.", "Tem o hit Levitating.", "Seu nome tem duas palavras."]),
("Naruto", "🍥🥷🦊", ["É um anime.", "O protagonista é um ninja.", "Sonha em ser Hokage."]),
("Round 6", "🦑🔺⭕", ["É uma série sul-coreana.", "Os participantes jogam por dinheiro.", "Tem jogos infantis perigosos na trama."]),
("Moana", "🌊🛶🌺", ["É uma animação da Disney.", "A protagonista viaja pelo oceano.", "Maui é seu companheiro."]),
("Peppa Pig", "🐷🌧️👧", ["É um desenho infantil.", "A personagem é um animal.", "Uma porquinha cor-de-rosa."]),
("Friends", "🛋️☕👫", ["É uma sitcom.", "Acompanha seis amigos.", "O café Central Perk é importante."]),
("Game of Thrones", "🐉⚔️👑", ["É uma série de fantasia.", "Há uma disputa pelo poder.", "Dragões e o Trono de Ferro."]),
("Shakira", "💃🐺🎤", ["É uma cantora colombiana.", "É conhecida por dançar.", "Cantou Hips Don't Lie."]),
("Bruno Mars", "🎩🎸🕺", ["É um cantor.", "Tem hits dançantes.", "Cantou Uptown Funk."]),
("O Diabo Veste Prada", "👠👗😈", ["É um filme.", "O tema é o mundo da moda.", "Miranda Priestly é a chefe."]),
("Jurassic Park", "🦖🌴🚙", ["É uma franquia de aventura.", "Há um parque temático.", "Dinossauros."]),
("Matrix", "💊🕶️💻", ["É ficção científica.", "A realidade é uma simulação.", "Neo e as pílulas coloridas."]),
("Avatar", "🔵🌌🌳", ["É ficção científica.", "A história se passa em Pandora.", "Os Na'vi são azuis."]),
("One Direction", "👬🎤1️⃣", ["É uma boy band.", "Começou com cinco integrantes.", "Harry, Zayn, Niall, Liam e Louis."]),
("Lady Gaga", "👑🎭🎤", ["É uma cantora e atriz.", "Tem o hit Bad Romance.", "Também atuou em Nasce Uma Estrela."]),
("A Pequena Sereia", "🧜‍♀️🐚🌊", ["É uma animação da Disney.", "A protagonista vive no fundo do mar.", "Ariel."]),
("Aladdin", "🧞‍♂️🪔🏜️", ["É uma animação.", "Um jovem encontra algo mágico.", "Um gênio sai de uma lâmpada."]),
("Mulan", "⚔️🐉🌸", ["É uma animação inspirada em uma lenda.", "A protagonista entra no exército disfarçada.", "Mulan."]),
("Enrolados", "👸💇‍♀️🏮", ["É uma animação de conto de fadas.", "A protagonista tem cabelos longos.", "Rapunzel."]),
("A Bela e a Fera", "🌹🏰🫖", ["É um clássico da Disney.", "Uma jovem vai morar em um castelo.", "Uma rosa encantada."]),
("Monstros S.A.", "👹🚪⚡", ["É uma animação da Pixar.", "Monstros trabalham em uma empresa.", "Sulley e Mike."]),
("Up: Altas Aventuras", "🏠🎈👴", ["É uma animação da Pixar.", "Um senhor faz uma viagem especial.", "Uma casa voa com balões."]),
("Ratatouille", "🐭👨‍🍳🇫🇷", ["É uma animação da Pixar.", "A história se passa em Paris.", "Um ratinho quer ser chef."]),
("Carros", "🚗🏁⚡", ["É uma animação da Pixar.", "Os personagens são veículos.", "Relâmpago McQueen."]),
("Coraline", "🚪🧵👁️", ["É uma fantasia sombria.", "Uma menina encontra uma passagem secreta.", "A Outra Mãe tem olhos de botão."]),
("Kung Fu Panda", "🐼🥋🍜", ["É uma animação de artes marciais.", "O protagonista é um panda.", "Po."]),
("One Piece", "🏴‍☠️🍖⛵", ["É um anime de piratas.", "O protagonista quer achar um tesouro.", "Luffy."]),
("Death Note", "📓🍎👹", ["É um anime de suspense.", "Um caderno tem poderes sobrenaturais.", "Light Yagami."]),
("Breaking Bad", "🧪💵🚐", ["É uma série criminal.", "Um professor de química entra no crime.", "Walter White."]),
("The Vampire Diaries", "🧛‍♂️🩸🌙", ["É uma série sobrenatural.", "Há vampiros e romances.", "Elena, Stefan e Damon."]),
("Gossip Girl", "📱👠🏙️", ["É uma série sobre jovens ricos.", "Segredos são publicados anonimamente.", "Serena e Blair."]),
("As Branquelas", "👱‍♀️👱‍♀️🚓", ["É um filme de comédia.", "Dois agentes fazem um disfarce.", "Os irmãos Wilson."]),
("Meninas Malvadas", "💅👛👑", ["É uma comédia adolescente.", "Um grupo popular manda na escola.", "Regina George."]),
("Jogos Vorazes", "🏹🔥🐦", ["É uma saga distópica.", "Jovens participam de uma competição.", "Katniss."]),
("Piratas do Caribe", "🏴‍☠️⚓🍹", ["É uma franquia de aventura.", "Tem navios e maldições.", "Jack Sparrow."]),
("Deadpool", "🔴⚔️🤪", ["É um filme de super-herói com humor.", "O protagonista fala com o público.", "Wade Wilson."]),
("Michael Jackson", "🕺🧤🌙", ["É conhecido como Rei do Pop.", "Seu passo famoso é o moonwalk.", "Cantou Thriller."]),
("Adele", "🎤💔🎹", ["É uma cantora britânica.", "É conhecida por baladas.", "Cantou Hello."]),
("Billie Eilish", "🖤🕷️🎧", ["É uma cantora americana.", "Tem estilo alternativo.", "Cantou Bad Guy."]),
("Ariana Grande", "🎤☁️💍", ["É uma cantora americana.", "Começou em uma série juvenil.", "Cantou 7 rings."]),
("BTS", "💜🎤7️⃣", ["É um grupo sul-coreano.", "Os fãs são chamados ARMY.", "Cantou Dynamite."]),
("Blackpink", "🖤💗🎤", ["É um grupo feminino sul-coreano.", "Tem quatro integrantes.", "Jisoo, Jennie, Rosé e Lisa."]),
("Neymar", "⚽🇧🇷🔟", ["É um jogador brasileiro.", "Já jogou no Barcelona e no PSG.", "Camisa 10."]),
("Cristiano Ronaldo", "⚽🇵🇹7️⃣", ["É um jogador português.", "É conhecido pela sigla CR7.", "Jogou no Real Madrid."]),
("Lionel Messi", "⚽🇦🇷🏆", ["É um jogador argentino.", "Ganhou a Copa do Mundo de 2022.", "É chamado de Pulga."]),
("Coxinha", "🍗🥟🇧🇷", ["É um salgado brasileiro.", "Tem recheio e massa.", "Geralmente leva frango."]),
("Brigadeiro", "🍫🥄🇧🇷", ["É um doce brasileiro.", "Leva leite condensado e chocolate.", "É coberto com granulado."]),
("Sushi", "🍣🍚🇯🇵", ["É um prato japonês.", "Pode levar arroz e peixe.", "É servido em pequenas porções."]),
("Açaí", "🫐🥣❄️", ["É popular no Brasil.", "É servido gelado.", "É feito de um fruto roxo."]),
("Capivara", "🦫🌿💧", ["É um animal sul-americano.", "Gosta de água.", "É o maior roedor do mundo."]),
("Pinguim", "🐧🧊🌊", ["É uma ave que não voa.", "Nada muito bem.", "Anda balançando."]),
("Polvo", "🐙🌊🧠", ["É um animal marinho.", "É muito inteligente.", "Tem oito braços."]),
("Coruja", "🦉🌙📚", ["É uma ave.", "É associada à sabedoria.", "Tem olhos grandes."]),
("Canguru", "🦘🇦🇺🌿", ["É um animal da Austrália.", "Se locomove aos saltos.", "A fêmea tem uma bolsa."]),
("Astronauta", "👩‍🚀🚀🌕", ["É uma profissão.", "Exige treinamento especial.", "Viaja para o espaço."]),
("Veterinário", "🐶🐱🩺", ["É uma profissão da saúde.", "Cuida de animais.", "Atende cães e gatos."]),
("Bombeiro", "🚒🔥🧑‍🚒", ["É uma profissão de emergência.", "Atua em incêndios e resgates.", "Usa caminhão e mangueira."]),
("Fotógrafo", "📷🖼️🌅", ["É uma profissão artística.", "Registra momentos.", "Trabalha com câmera."]),
]

# Perguntas e desafios do V&D: todos os participantes devem ser adultos.
# Os níveis são usados para selecionar a intensidade da rodada.
TRUTHS = {
    1: [
        "Qual foi a coisa mais romântica que alguém já fez por você?",
        "Você tem um tipo específico de pessoa por quem costuma se interessar?",
        "Qual foi a pior cantada que já funcionou com você?",
        "Qual foi a atitude mais ousada que você já tomou para ficar com alguém?",
        "Você ainda tem sentimentos por algum ex?",
        "Qual é uma coisa que você considera irresistível?",
        "Qual foi sua primeira paixão famosa ou fictícia?",
        "Você já teve um amor não correspondido?",
        "Qual é sua linguagem do amor?",
        "Qual foi a última vez que alguém te fez corar?",
        "Você já sonhou romanticamente com alguém deste grupo?",
        "Qual é seu prazer secreto que pouca gente conhece?",
        "Você prefere algo casual ou romance é fundamental?",
        "Qual foi o encontro mais estranho que já teve?",
        "Qual foi o maior mico que pagou tentando impressionar alguém?",
        "Você já stalkeou alguém antes de um encontro?",
        "Qual celebridade você considera muito atraente?",
        "Você prefere pessoas tímidas ou confiantes?",
        "Qual foi a mensagem mais ousada que já enviou?",
        "Você já beijou alguém e se arrependeu logo depois?",
        "Qual é a característica mais sexy que você procura em alguém?",
        "Você já teve um romance durante uma viagem?",
        "Qual é a melhor maneira de alguém flertar com você?",
        "Você já ficou com alguém do trabalho ou da escola?",
        "Qual foi a maior diferença entre sua primeira impressão e a realidade de alguém?",
    ],
    2: [
        "Qual foi a coisa mais sexy que alguém já te disse?",
        "Você prefere sexo com as luzes acesas ou apagadas?",
        "Que roupa faz você se sentir mais atraente?",
        "Algemas ou vendas: teria curiosidade de experimentar?",
        "Você já enviou uma foto sensual para alguém?",
        "Você prefere uma experiência curta e intensa ou longa e demorada?",
        "Qual atividade íntima você tem curiosidade, mas ainda não experimentou?",
        "Qual foi a situação mais constrangedora que já aconteceu durante o sexo?",
        "Você gosta mais de provocar ou de ser provocado?",
        "Qual parte não óbvia do seu corpo gosta que toquem?",
        "Você prefere tomar a iniciativa ou que a outra pessoa tome?",
        "Você já fingiu um orgasmo?",
        "Você tem alguma fantasia de interpretação de papéis?",
        "Qual é sua posição sexual favorita, se quiser contar?",
        "Você gosta de conversar sobre desejos antes da intimidade?",
        "Qual foi a experiência íntima mais inesperada que já teve?",
        "Você já teve vontade de ficar com duas pessoas do mesmo grupo?",
        "Você prefere carinho e calma ou intensidade?",
        "Você já assistiu conteúdo adulto acompanhado?",
        "Qual é o limite que nunca ultrapassaria na intimidade?",
        "Você gosta de receber elogios durante o sexo?",
        "Você já teve uma experiência em que mudou de ideia no meio? O que fez?",
        "Você teria curiosidade de usar um brinquedo sexual?",
        "Você prefere dominar a situação ou deixar a outra pessoa conduzir?",
        "Qual foi o lugar mais inusitado em que já beijou alguém?",
    ],
    3: [
        "Qual é um fetiche seu que se sente confortável em contar?",
        "Você prefere fazer sexo oral ou receber?",
        "Você prefere dar ou receber uma palmada consensual?",
        "Você é mais dominante, submisso(a) ou varia conforme a pessoa?",
        "Você já teve uma fantasia sexual com alguém que não deveria?",
        "Qual é sua fantasia sexual mais secreta, se quiser revelar?",
        "Você teria curiosidade de experimentar sexo com venda nos olhos?",
        "Você prefere amarrar ou ser amarrado(a), sempre com consentimento?",
        "Você já teve curiosidade de participar de um ménage?",
        "Você gosta de sexo mais intenso ou mais delicado?",
        "Você já experimentou algum brinquedo sexual? Qual tipo?",
        "Você prefere engolir ou cuspir? Responda apenas se quiser.",
        "Você tem curiosidade sobre algum tipo de prática sexual específica?",
        "Você gosta de falar sacanagem ou prefere silêncio e gestos?",
        "Você já teve uma experiência sexual em um lugar arriscado?",
        "Você prefere receber ordens ou dar ordens durante a intimidade?",
        "Qual é uma fantasia que teria coragem de realizar com alguém de confiança?",
        "Você já teve uma experiência com mais de uma pessoa?",
        "Você gosta de estímulos nos pés ou isso não faz parte dos seus interesses?",
        "Você já conversou sobre limites e palavras de segurança antes de experimentar algo?",
        "Você prefere sexo espontâneo ou planejado?",
        "Você tem curiosidade sobre swing ou festas adultas?",
        "Você já gravou ou aceitaria gravar um momento íntimo com consentimento e privacidade?",
        "Você prefere receber sexo oral ou fazer?",
        "Qual é a coisa mais ousada que já pediu a alguém na intimidade?",
    ],
    4: [
        "Você já realizou uma fantasia sexual que parecia impossível?",
        "Qual é a fantasia sexual mais ousada que se sente confortável em compartilhar?",
        "Você prefere cuspir ou engolir? Só responda se estiver à vontade.",
        "Você teria interesse em experimentar uma dinâmica de dominação e submissão consensual?",
        "Você já participou de uma experiência sexual com mais de duas pessoas?",
        "Você teria curiosidade de fazer sexo em um lugar ao ar livre, privado e seguro?",
        "Você gosta de sexo anal ou teria curiosidade de conversar sobre isso?",
        "Você já teve uma experiência sexual tão intensa que precisou de uma pausa?",
        "Qual é o brinquedo sexual mais diferente que já usou ou gostaria de experimentar?",
        "Você já teve uma fantasia envolvendo alguém deste grupo? Não precisa dizer quem.",
        "Você teria curiosidade de fazer um striptease para alguém de confiança?",
        "Você gosta de marcas leves, como arranhões ou mordidas, com consentimento?",
        "Você já experimentou role-play erótico? Qual tema escolheria?",
        "Você teria curiosidade de explorar uma fantasia com venda, amarras ou comandos?",
        "Você prefere penetração mais profunda ou mais superficial, se aplicável?",
        "Você já teve uma experiência íntima em que precisou interromper por desconforto?",
        "Você toparia conversar sobre uma fantasia a três, mesmo que não fosse realizá-la?",
        "Você gosta de receber ou dar ordens durante o sexo?",
        "Qual prática sexual você não faria de jeito nenhum?",
        "Você já se masturbou pensando em alguém conhecido? Não precisa identificar a pessoa.",
        "Você já teve curiosidade de visitar um clube adulto?",
        "Você prefere sexo oral ou penetração, se tivesse que escolher?",
        "Você já teve uma experiência íntima que nunca contou a ninguém?",
        "Qual é seu maior limite na intimidade e por que ele é importante?",
        "O que te excita mais: antecipação, conversa provocante ou contato físico?",
    ],
}

DARES = {
    1: [
        "Faça uma cantada criativa para alguém do grupo que aceite participar.",
        "Escolha alguém para um duelo de olhares por 20 segundos.",
        "Diga três elogios sinceros e diferentes a alguém do grupo.",
        "Faça uma declaração romântica dramática para um objeto.",
        "Mande um beijo no ar para alguém que aceite a brincadeira.",
        "Improvise uma cantada usando o nome de uma pessoa voluntária.",
        "Conte sua melhor cantada com a maior confiança possível.",
        "Escolha alguém para trocar elogios por 30 segundos.",
        "Faça uma pose de capa de revista sensual, sem contato físico.",
        "Diga qual seria seu encontro ideal em 20 segundos.",
    ],
    2: [
        "Faça uma cantada ousada para alguém que aceite participar.",
        "Sussurre uma frase provocante para o grupo ouvir, sem direcionar a ninguém.",
        "Escolha alguém para um duelo de dança de 20 segundos.",
        "Faça um striptease cômico de 10 segundos, mantendo a roupa.",
        "Descreva seu beijo ideal em três frases.",
        "Faça uma declaração sedutora para uma cadeira como se fosse novela.",
        "Escolha uma pessoa voluntária e troquem uma pergunta de flerte.",
        "Recrie sua melhor pose de foto de perfil sensual.",
        "Faça uma imitação de alguém tentando seduzir em um filme.",
        "Diga uma frase de duplo sentido sem rir.",
    ],
    3: [
        "Leia uma cantada bem ousada em voz sedutora para o grupo.",
        "Faça uma dança provocante por 15 segundos, mantendo a roupa.",
        "Descreva uma fantasia romântica ou sensual sem citar nomes.",
        "Escolha alguém voluntário para um duelo de dança sensual, sem contato obrigatório.",
        "Diga em voz alta uma preferência íntima que se sinta confortável em revelar.",
        "Faça uma cena de sedução de novela com uma pessoa voluntária.",
        "Conte uma história inventada de encontro muito quente em 30 segundos.",
        "Escolha alguém voluntário e troquem elogios provocantes, sem comentários sobre limites físicos.",
        "Faça uma pose de calendário adulto, mantendo a roupa.",
        "Leia uma mensagem de flerte inventada como se fosse real.",
    ],
    4: [
        "Faça um striptease teatral de 20 segundos sem tirar nenhuma peça de roupa.",
        "Conte uma fantasia adulta que você aceitaria explorar com consentimento.",
        "Faça uma cena de sedução improvisada com alguém que aceite participar.",
        "Descreva, sem demonstrar, uma experiência íntima que gostaria de experimentar.",
        "Escolha alguém voluntário para uma troca de perguntas picantes; cada um pode pular.",
        "Faça uma dança provocante para a câmera sem se despir.",
        "Diga uma frase de duplo sentido para o grupo sem rir.",
        "Finja estar em uma entrevista sobre suas preferências íntimas e responda uma pergunta escolhida por você.",
        "Crie uma cantada explícita no tom de uma novela, sem direcionar a quem não consentiu.",
        "Escolha uma pessoa voluntária para um duelo de olhares e elogios por 30 segundos.",
    ],
}

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS scores(
        user_id INTEGER PRIMARY KEY, name TEXT NOT NULL, points INTEGER NOT NULL DEFAULT 0)""")
    con.execute("""CREATE TABLE IF NOT EXISTS used_prompts(
        kind TEXT NOT NULL, prompt TEXT NOT NULL, PRIMARY KEY(kind,prompt))""")
    con.commit()
    return con

def add_score(user, points):
    con = db()
    con.execute("""INSERT INTO scores(user_id,name,points) VALUES(?,?,?)
        ON CONFLICT(user_id) DO UPDATE SET name=excluded.name, points=points+excluded.points""",
        (user.id, user.full_name, points))
    con.commit()
    con.close()

def clean(value):
    value = unicodedata.normalize("NFKD", value.lower())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", value)

def draw_unique(kind, pool, limit=1):
    con = db()
    unique = list({item[0]: item for item in pool}.values())
    used = {row[0] for row in con.execute(
        "SELECT prompt FROM used_prompts WHERE kind=?", (kind,)).fetchall()}
    remaining = [item for item in unique if item[0] not in used]
    if not remaining:
        con.execute("DELETE FROM used_prompts WHERE kind=?", (kind,))
        remaining = unique[:]
    chosen = random.sample(remaining, min(limit, len(remaining)))
    con.executemany("INSERT OR IGNORE INTO used_prompts(kind,prompt) VALUES(?,?)",
                    [(item[0],) for item in chosen])
    con.commit()
    con.close()
    return chosen

games = {}
vd_games = {}
anon_wait = set()

def is_group(update):
    return update.effective_chat and update.effective_chat.type in (ChatType.GROUP, ChatType.SUPERGROUP)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎮 Bot do Ícarus!\n\n"
        "/ajuda — comandos\n/anonimo — enviar recado anônimo no privado\n"
        "/palavras — adivinhe 10 palavras\n/emoji — adivinhe pelos emojis\n"
        "/vd — entrar no Verdade ou Desafio +18\n/vd_iniciar — iniciar com 2+ pessoas\n"
        "/placar — ranking geral\n\n"
        "Verdade ou Desafio é destinado somente a adultos. Todos podem pular."
    )

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎲 JOGOS DO ÍCARUS\n"
        "/palavras — rodada de 10 palavras\n/emoji — rodada de 10 enigmas\n"
        "/dica — próxima dica (30/20/10/5 pontos)\n/pular — passar sem pontuar\n"
        "/vd — entrar no Verdade ou Desafio +18\n/vd_sair — sair da lista\n"
        "/vd_iniciar — iniciar com 2 ou mais participantes\n"
        "/placar — ranking geral\n/anonimo — recado privado para o grupo.\n\n"
        "Perguntas, palavras e enigmas não se repetem até o banco acabar."
    )

async def anonimo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != ChatType.PRIVATE:
        await update.message.reply_text("Para mandar um recado, abra meu privado e use /anonimo.")
        return
    anon_wait.add(update.effective_user.id)
    await update.message.reply_text("✉️ Escreva agora seu recado. Vou publicar no grupo sem mostrar seu nome.")

async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg or not msg.text:
        return
    uid = update.effective_user.id
    if update.effective_chat.type == ChatType.PRIVATE and uid in anon_wait:
        anon_wait.discard(uid)
        group_id = os.getenv("GRUPO_ID", "")
        try:
            if not group_id:
                raise ValueError("GRUPO_ID não configurado")
            await context.bot.send_message(chat_id=int(group_id), text="✉️ Correio anônimo:\n\n" + msg.text)
            await msg.reply_text("Recado enviado ao grupo! ❤️")
        except Exception:
            anon_wait.add(uid)
            await msg.reply_text("Não consegui publicar. Confira o GRUPO_ID e se o bot pode enviar mensagens no grupo.")
        return
    if not is_group(update):
        return
    game = games.get(str(update.effective_chat.id))
    if game and game["active"]:
        item = game["items"][game["index"]]
        if clean(msg.text) == clean(item["answer"]):
            points = [30, 20, 10, 5][min(game["hints"], 3)]
            add_score(update.effective_user, points)
            await msg.reply_text(f"🎉 {update.effective_user.full_name} acertou {item['answer']}! +{points} pontos.")
            game["index"] += 1
            game["hints"] = 0
            await show_question(update.effective_chat.id)

def mask(answer):
    return " ".join("_" if c.isalpha() else c for c in answer)

def make_items(kind):
    chosen = draw_unique(kind, WORDS if kind == "words" else EMOJIS, 10)
    if kind == "words":
        return [{"answer": x[0], "clues": x[1], "display": mask(x[0])} for x in chosen]
    return [{"answer": x[0], "clues": x[2], "display": x[1]} for x in chosen]

async def start_quiz(update, context, kind):
    if not is_group(update):
        await update.message.reply_text("Esse jogo funciona dentro do grupo. 😊")
        return
    key = str(update.effective_chat.id)
    if games.get(key, {}).get("active"):
        await update.message.reply_text("Já tem uma rodada em andamento! Use /dica ou /pular.")
        return
    games[key] = {"active": True, "kind": kind, "items": make_items(kind), "index": 0, "hints": 0}
    title = "🔤 ADIVINHE AS 10 PALAVRAS" if kind == "words" else "🧩 ADIVINHE PELOS EMOJIS"
    await update.message.reply_text(
        f"{title}\nSem dicas: 30 pontos; 1 dica: 20; 2 dicas: 10; 3 dicas: 5. Pular: 0.\nUse /dica e /pular."
    )
    await show_question(update.effective_chat.id)

async def show_question(chat_id):
    game = games.get(str(chat_id))
    if not game or game["index"] >= len(game["items"]):
        if game:
            game["active"] = False
        await bot_app.bot.send_message(chat_id=chat_id, text="🏁 Fim da rodada! Use /placar para ver o ranking.")
        return
    item = game["items"][game["index"]]
    await bot_app.bot.send_message(
        chat_id=chat_id,
        text=f"Desafio {game['index'] + 1}/10\n{item['display']}\n\nQual é a resposta?"
    )

async def palavras(update, context):
    await start_quiz(update, context, "words")

async def emoji(update, context):
    await start_quiz(update, context, "emoji")

async def dica(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game = games.get(str(update.effective_chat.id))
    if not game or not game["active"]:
        await update.message.reply_text("Não há desafio ativo. Comece com /palavras ou /emoji.")
        return
    if game["hints"] >= 3:
        await update.message.reply_text("Você já recebeu as três dicas desta pergunta.")
        return
    game["hints"] += 1
    clue = game["items"][game["index"]]["clues"][game["hints"] - 1]
    await update.message.reply_text(f"💡 Dica {game['hints']}/3: {clue}")

async def pular(update: Update, context: ContextTypes.DEFAULT_TYPE):
    game = games.get(str(update.effective_chat.id))
    if not game or not game["active"]:
        await update.message.reply_text("Não há desafio ativo.")
        return
    answer = game["items"][game["index"]]["answer"]
    await update.message.reply_text(f"⏭️ Resposta: {answer}. Ninguém pontua nesta.")
    game["index"] += 1
    game["hints"] = 0
    await show_question(update.effective_chat.id)

async def placar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    con = db()
    rows = con.execute("SELECT name,points FROM scores ORDER BY points DESC,name ASC LIMIT 10").fetchall()
    con.close()
    if not rows:
        await update.message.reply_text("Ainda não há pontos. Vamos jogar! 🎮")
        return
    lines = ["🏆 RANKING GERAL"]
    lines += [f"{i}. {name} — {points} pontos" for i, (name, points) in enumerate(rows, 1)]
    await update.message.reply_text("\n".join(lines))

async def vd_entrar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_group(update):
        await update.message.reply_text("Entre pelo grupo usando /vd.")
        return
    key = str(update.effective_chat.id)
    state = vd_games.setdefault(key, {"players": {}, "used": [], "skipped": [], "current": None, "active": False})
    user = update.effective_user
    state["players"][user.id] = user.full_name
    await update.message.reply_text(f"🙋 {user.full_name} entrou! Participantes: {len(state['players'])}.")

async def vd_sair(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = str(update.effective_chat.id)
    state = vd_games.get(key)
    if state:
        state["players"].pop(update.effective_user.id, None)
        if state.get("current") == update.effective_user.id and state.get("active"):
            await update.message.reply_text("Você saiu da lista. A pessoa atual será pulada.")
            await vd_next(update.effective_chat.id)
            return
    await update.message.reply_text("Você saiu da lista do Verdade ou Desafio.")

async def vd_iniciar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_group(update):
        await update.message.reply_text("Inicie o jogo dentro do grupo.")
        return
    key = str(update.effective_chat.id)
    state = vd_games.get(key)
    if not state or len(state["players"]) < 2:
        await update.message.reply_text("Pelo menos 2 pessoas precisam entrar com /vd.")
        return
    state.update({"active": True, "used": [], "skipped": [], "current": None})
    await update.message.reply_text("🌶️ Verdade ou Desafio +18 iniciado! Somente adultos. Todos podem pular sem explicar.")
    await vd_next(update.effective_chat.id)

async def vd_next(chat_id):
    state = vd_games.get(str(chat_id))
    if not state:
        return
    available = [uid for uid in state["players"] if uid not in state["used"] and uid not in state["skipped"]]
    if not available:
        state["used"] = []
        state["skipped"] = []
        available = list(state["players"])
    if not available:
        state["active"] = False
        state["current"] = None
        await bot_app.bot.send_message(chat_id=chat_id, text="O jogo terminou: não há participantes.")
        return
    state["current"] = random.choice(available)
    state["used"].append(state["current"])
    name = state["players"][state["current"]]
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("💬 Verdade", callback_data="vd:truth"),
         InlineKeyboardButton("🔥 Desafio", callback_data="vd:dare")],
        [InlineKeyboardButton("⏭️ Pular pessoa", callback_data="vd:skip")]
    ])
    await bot_app.bot.send_message(chat_id=chat_id, text=f"🎯 Vez de {name}! Escolha uma opção:", reply_markup=keyboard)

async def vd_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    state = vd_games.get(str(query.message.chat_id))
    if not state or not state["active"]:
        return
    action = query.data.split(":")[1]
    if action == "skip":
        current = state.get("current")
        if current is not None:
            state["skipped"].append(current)
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("⏭️ Pessoa pulada. Vamos para a próxima!")
        await vd_next(query.message.chat_id)
        return
    if query.from_user.id != state.get("current"):
        await query.answer("Só a pessoa sorteada pode escolher.", show_alert=True)
        return
    level = random.choices([1, 2, 3, 4], weights=[20, 30, 30, 20], k=1)[0]
    if action == "truth":
        prompt = draw_unique(f"vd_truth_{level}", [(x, []) for x in TRUTHS[level]], 1)[0][0]
        label = f"💬 VERDADE { '🌶️' * level }"
    else:
        prompt = draw_unique(f"vd_dare_{level}", [(x, []) for x in DARES[level]], 1)[0][0]
        label = f"🔥 DESAFIO { '🌶️' * level }"
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Concluí", callback_data="vd:done"),
        InlineKeyboardButton("⏭️ Pular rodada", callback_data="vd:roundskip")
    ]])
    await query.edit_message_text(f"{label}\n\n{prompt}\n\nSe não quiser responder ou fazer, escolha pular.", reply_markup=keyboard)

async def vd_finish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    state = vd_games.get(str(query.message.chat_id))
    if not state or not state["active"] or query.from_user.id != state.get("current"):
        await query.answer("Só a pessoa da vez pode concluir ou pular.", show_alert=True)
        return
    action = query.data.split(":")[1]
    await query.edit_message_reply_markup(reply_markup=None)
    if action == "roundskip":
        await query.message.reply_text("⏭️ Rodada pulada. Sem pressão! Próxima pessoa.")
    else:
        await query.message.reply_text("Boa! Próxima pessoa. 🎉")
    await vd_next(query.message.chat_id)

async def post_init(application):
    if PUBLIC_URL:
        await application.bot.set_webhook(url=PUBLIC_URL + WEBHOOK_PATH, secret_token=WEBHOOK_SECRET)

@asynccontextmanager
async def lifespan(app):
    if bot_app:
        await bot_app.initialize()
        await bot_app.start()
        await post_init(bot_app)
    yield
    if bot_app:
        await bot_app.bot.delete_webhook()
        await bot_app.stop()
        await bot_app.shutdown()

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def home():
    return {"status": "Bot do Icarus online"}

@app.get("/health")
async def health():
    return {"ok": True, "service": "bot-do-icarus-sem-gartic"}

@app.post(WEBHOOK_PATH)
async def telegram_webhook(request: Request):
    if not bot_app:
        raise HTTPException(503, "BOT_TOKEN não configurado")
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        raise HTTPException(403, "forbidden")
    update = Update.de_json(await request.json(), bot_app.bot)
    await bot_app.process_update(update)
    return {"ok": True}

if bot_app:
    bot_app.add_handler(CommandHandler("start", start))
    bot_app.add_handler(CommandHandler("ajuda", ajuda))
    bot_app.add_handler(CommandHandler("anonimo", anonimo))
    bot_app.add_handler(CommandHandler("palavras", palavras))
    bot_app.add_handler(CommandHandler("emoji", emoji))
    bot_app.add_handler(CommandHandler("dica", dica))
    bot_app.add_handler(CommandHandler("pular", pular))
    bot_app.add_handler(CommandHandler("placar", placar))
    bot_app.add_handler(CommandHandler("vd", vd_entrar))
    bot_app.add_handler(CommandHandler("vd_sair", vd_sair))
    bot_app.add_handler(CommandHandler("vd_iniciar", vd_iniciar))
    bot_app.add_handler(CallbackQueryHandler(vd_button, pattern=r"^vd:(truth|dare|skip)$"))
    bot_app.add_handler(CallbackQueryHandler(vd_finish, pattern=r"^vd:(done|roundskip)$"))
    bot_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))
