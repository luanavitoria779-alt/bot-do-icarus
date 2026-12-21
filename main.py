import os
import re
import random
import sqlite3
import logging
import unicodedata
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("icarus")

TOKEN = os.getenv("BOT_TOKEN", "")
GROUP_ID = os.getenv("GRUPO_ID", "")
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "troque-por-um-segredo-longo")
WEBHOOK_PATH = f"/telegram/{WEBHOOK_SECRET}"
DB_PATH = os.getenv("DB_PATH", "icarus.sqlite3")
bot_app = Application.builder().token(TOKEN).build() if TOKEN else None

# Banco de palavras: nome + três pistas. Os temas são montados automaticamente.
WORDS = [
("Harry Potter", ["É uma história de fantasia.", "A escola da história se chama Hogwarts.", "O protagonista tem uma cicatriz na testa."]),
("Stranger Things", ["É uma série de suspense e ficção.", "Há um lugar chamado Mundo Invertido.", "Uma das personagens principais é Onze."]),
("Justin Bieber", ["É um cantor canadense.", "Começou a ganhar fama ainda adolescente.", "Cantou o sucesso Baby."]),
("Rihanna", ["É uma cantora de Barbados.", "Também ficou conhecida no mundo da maquiagem.", "Um de seus hits é Umbrella."]),
("Shrek", ["É uma animação de comédia.", "O personagem principal vive em um pântano.", "Seu melhor amigo é um Burro falante."]),
("Frozen", ["É uma animação musical da Disney.", "A história acompanha duas irmãs.", "Uma delas canta Let It Go."]),
("Homem-Aranha", ["É um super-herói dos quadrinhos.", "Ele consegue escalar paredes.", "Peter Parker é uma de suas identidades."]),
("Barbie", ["É uma personagem muito famosa.", "Tem filmes, brinquedos e várias profissões.", "É uma boneca associada à cor rosa."]),
("Titanic", ["É um filme romântico e dramático.", "A história envolve um navio famoso.", "Os protagonistas são Jack e Rose."]),
("Wandinha", ["É uma série de comédia e mistério.", "A personagem estuda na Escola Nunca Mais.", "Ela faz parte da Família Addams."]),
("The Walking Dead", ["É uma série de sobrevivência.", "O mundo da história está cheio de zumbis.", "Rick Grimes é um dos personagens centrais."]),
("Velozes e Furiosos", ["É uma franquia de ação.", "Carros e corridas são muito importantes.", "Dominic Toretto fala muito sobre família."]),
("Bob Esponja", ["É um desenho animado.", "O personagem mora no fundo do mar.", "Ele vive em um abacaxi na Fenda do Biquíni."]),
("Toy Story", ["É uma animação da Pixar.", "Os personagens principais são brinquedos.", "Woody e Buzz são protagonistas."]),
("Divertida Mente", ["É uma animação sobre sentimentos.", "A história se passa na mente de uma menina.", "Alegria e Tristeza são personagens."]),
("Beyoncé", ["É uma cantora americana.", "Fez parte do Destiny's Child.", "Um de seus sucessos é Single Ladies."]),
("Taylor Swift", ["É uma cantora e compositora.", "Sua turnê ficou conhecida como The Eras Tour.", "Seus fãs são chamados Swifties."]),
("Zayn Malik", ["É um cantor britânico.", "Já fez parte de uma boy band muito famosa.", "Foi integrante do One Direction."]),
("The Weeknd", ["É um cantor canadense.", "Tem uma música chamada Blinding Lights.", "Seu nome artístico começa com The."]),
("Anitta", ["É uma cantora brasileira.", "Ficou conhecida com Show das Poderosas.", "Cantou o hit Envolver."]),
("Minecraft", ["É um videogame de construção.", "O mundo é formado por blocos.", "Um inimigo famoso é o Creeper."]),
("Sonic", ["É um personagem de videogame.", "É conhecido por sua velocidade.", "É um ouriço azul."]),
("O Rei Leão", ["É uma animação da Disney.", "A história se passa na savana.", "O protagonista é Simba."]),
("Procurando Nemo", ["É uma animação que se passa no oceano.", "Um peixe-palhaço desaparece.", "Dory ajuda na busca."]),
("Chaves", ["É uma série mexicana de comédia.", "Grande parte da história acontece em uma vila.", "O personagem principal tem um barril."]),
("La Casa de Papel", ["É uma série sobre um grande assalto.", "Os assaltantes usam macacões vermelhos.", "O líder do plano é chamado Professor."]),
("Bridgerton", ["É uma série de época.", "A história acompanha famílias da alta sociedade.", "Uma colunista misteriosa é Lady Whistledown."]),
("Crepúsculo", ["É uma saga de romance sobrenatural.", "Tem vampiros e lobisomens.", "Bella e Edward são personagens centrais."]),
("Meu Malvado Favorito", ["É uma animação de comédia.", "Tem pequenos ajudantes amarelos.", "Gru é o personagem principal."]),
("Pikachu", ["É um personagem de anime e jogos.", "É amigo de Ash.", "É amarelo e solta eletricidade."]),
("Naruto", ["É um anime japonês.", "O protagonista é um ninja.", "Ele sonha em ser Hokage."]),
("Avenida Brasil", ["É uma novela brasileira.", "Tem uma rivalidade marcante entre Nina e Carminha.", "Parte da história se passa no lixão."]),
("Chiquititas", ["É uma novela infantojuvenil.", "A história acompanha crianças em um orfanato.", "Mili é uma das personagens."]),
("Pizza", ["É uma comida muito popular.", "Pode ter muitos sabores e coberturas.", "É feita com massa redonda e assada."]),
("Girafa", ["É um animal.", "Vive em regiões da África.", "É conhecida pelo pescoço comprido."]),
("Dentista", ["É uma profissão da área da saúde.", "Cuida da saúde bucal.", "Trata dos dentes."]),
("Micro-ondas", ["É um eletrodoméstico.", "É usado para aquecer alimentos.", "Tem um prato giratório em muitos modelos."]),
("Golfinho", ["É um animal marinho.", "É conhecido por sua inteligência.", "Usa sons para se orientar na água."]),
("Chocolate", ["É um doce muito popular.", "Pode ser ao leite, branco ou amargo.", "É feito a partir do cacau."]),
("Cinderela", ["É um conto de fadas.", "A personagem vai a um baile.", "Ela perde um sapatinho de cristal."]),
("Friends", ["É uma série de comédia.", "A história acompanha um grupo de amigos em Nova York.", "Ross, Rachel, Monica, Chandler, Joey e Phoebe."]),
("Game of Thrones", ["É uma série de fantasia medieval.", "Há disputas por um trono.", "Dragões e casas nobres fazem parte da história."]),
("Grey's Anatomy", ["É uma série de drama médico.", "A história acontece em um hospital.", "Meredith Grey é a protagonista."]),
("Round 6", ["É uma série sul-coreana.", "Os participantes enfrentam jogos perigosos.", "Os jogos infantis fazem parte da trama."]),
("Moana", ["É uma animação da Disney.", "A protagonista atravessa o oceano.", "Maui é um semideus que a acompanha."]),
("Encanto", ["É uma animação da Disney.", "A história acompanha a família Madrigal.", "Mirabel é a única sem um dom mágico."]),
("Madagascar", ["É uma animação sobre animais.", "Os personagens saem de um zoológico.", "Alex é um leão e Marty uma zebra."]),
("Meu Primeiro Amor", ["É um filme de drama e romance.", "A história acompanha duas crianças vizinhas.", "O título fala de um sentimento especial."]),
("Wicked", ["É um musical adaptado para o cinema.", "A história se passa no mundo de Oz.", "Tem as personagens Elphaba e Glinda."]),
("Dua Lipa", ["É uma cantora britânica.", "Tem músicas como Levitating.", "Seu nome tem duas palavras."]),
("Shakira", ["É uma cantora colombiana.", "É conhecida por dançar e rebolar.", "Cantou Hips Don't Lie."]),
("Bruno Mars", ["É um cantor americano.", "Tem hits como Just the Way You Are.", "Também canta Uptown Funk."]),
("Lady Gaga", ["É uma cantora e atriz americana.", "Tem um hit chamado Bad Romance.", "Também atuou em Nasce Uma Estrela."]),
("Ed Sheeran", ["É um cantor britânico.", "Toca violão em muitos shows.", "Cantou Shape of You."]),
("One Direction", ["É uma boy band britânica.", "Teve cinco integrantes no começo.", "Harry, Zayn, Niall, Liam e Louis."]),
("Peppa Pig", ["É um desenho infantil.", "A personagem principal é um animal.", "É uma porquinha cor-de-rosa."]),
("Tom e Jerry", ["É um desenho clássico.", "Um personagem vive perseguindo o outro.", "É um gato e um rato."]),
("As Meninas Superpoderosas", ["É um desenho animado.", "As protagonistas têm superpoderes.", "Florzinha, Lindinha e Docinho."]),
("Dragon Ball", ["É um anime de luta.", "O protagonista é Goku.", "As esferas do dragão realizam desejos."]),
("The Last of Us", ["É uma série e também um videogame.", "O mundo foi devastado por uma infecção.", "Joel e Ellie viajam juntos."]),
("O Diabo Veste Prada", ["É um filme sobre o mundo da moda.", "A chefe é Miranda Priestly.", "Andy trabalha em uma revista de moda."]),
("Jurassic Park", ["É uma franquia de aventura e ficção.", "Um parque tem criaturas pré-históricas.", "Dinossauros voltam à vida."]),
("Matrix", ["É um filme de ficção científica.", "A realidade apresentada não é o que parece.", "Neo escolhe entre uma pílula azul e uma vermelha."]),
("Avatar", ["É um filme de ficção científica.", "A história se passa em Pandora.", "Os habitantes azuis são os Na'vi."]),
("A Pequena Sereia", ["É uma animação clássica da Disney.", "A protagonista vive no fundo do mar.", "Ariel faz um acordo para conhecer a superfície."]),
("Aladdin", ["É uma animação da Disney.", "Um jovem encontra uma lâmpada mágica.", "O Gênio concede desejos."]),
("Mulan", ["É uma animação inspirada em uma lenda chinesa.", "A protagonista se disfarça para entrar no exército.", "Ela salva a China no lugar do pai."]),
("Enrolados", ["É uma animação de conto de fadas.", "A protagonista tem cabelos muito compridos.", "Rapunzel conhece Flynn Rider."]),
("A Bela e a Fera", ["É um clássico da Disney.", "Uma jovem vai morar em um castelo.", "Uma rosa encantada está ligada à maldição."]),
("Monstros S.A.", ["É uma animação da Pixar.", "Monstros trabalham assustando crianças.", "Sulley e Mike são a dupla principal."]),
("Up: Altas Aventuras", ["É uma animação da Pixar.", "Um senhor viaja com uma casa.", "A casa voa com milhares de balões."]),
("Os Incríveis", ["É uma animação sobre uma família.", "Os personagens têm superpoderes.", "A família Parr é de super-heróis."]),
("Ratatouille", ["É uma animação da Pixar.", "A história se passa em Paris.", "Um ratinho sonha em ser chef."]),
("Carros", ["É uma animação da Pixar.", "Os personagens são veículos.", "Relâmpago McQueen é o protagonista."]),
("Viva: A Vida é uma Festa", ["É uma animação sobre família e música.", "A história visita o mundo dos mortos.", "Miguel quer ser músico e conhece Héctor."]),
("O Estranho Mundo de Jack", ["É uma animação com clima de Halloween.", "O protagonista é o rei das abóboras.", "Jack Skellington tenta organizar o Natal."]),
("Coraline", ["É uma animação de fantasia sombria.", "Uma menina encontra uma porta secreta.", "A Outra Mãe tem botões no lugar dos olhos."]),
("A Era do Gelo", ["É uma franquia de animação.", "A história acompanha animais pré-históricos.", "Sid, Manny e Diego formam o grupo."]),
("Kung Fu Panda", ["É uma animação de artes marciais.", "O protagonista é um panda.", "Po se torna o Dragão Guerreiro."]),
("Como Treinar o Seu Dragão", ["É uma franquia de animação.", "Um jovem faz amizade com um dragão.", "Soluço e Banguela são inseparáveis."]),
("Meu Vizinho Totoro", ["É uma animação japonesa do Studio Ghibli.", "Duas irmãs conhecem criaturas da floresta.", "Uma criatura grande e fofa se chama Totoro."]),
("Demon Slayer", ["É um anime japonês.", "O protagonista luta contra demônios.", "Tanjiro procura uma cura para Nezuko."]),
("One Piece", ["É um anime e mangá de piratas.", "O protagonista quer encontrar um tesouro lendário.", "Monkey D. Luffy quer ser o Rei dos Piratas."]),
("Pokémon", ["É uma franquia de jogos e animações.", "Treinadores capturam criaturas.", "Pikachu é um dos personagens mais famosos."]),
("Sailor Moon", ["É um anime de garotas mágicas.", "A protagonista luta pelo amor e pela justiça.", "Usagi Tsukino se transforma na guerreira lunar."]),
("Death Note", ["É um anime de suspense.", "Um caderno tem poder sobrenatural.", "Light Yagami encontra o caderno de um shinigami."]),
("Attack on Titan", ["É um anime de ação.", "A humanidade vive protegida por muralhas.", "Eren Yeager enfrenta titãs."]),
("Euphoria", ["É uma série dramática adolescente.", "A história acompanha jovens e seus conflitos.", "Zendaya interpreta Rue."]),
("The Big Bang Theory", ["É uma sitcom.", "Acompanha amigos cientistas e vizinhos.", "Sheldon Cooper é um dos protagonistas."]),
("Modern Family", ["É uma série de comédia.", "Acompanha diferentes núcleos de uma família.", "Jay, Gloria, Phil e Claire fazem parte dela."]),
("Prison Break", ["É uma série de suspense.", "Um homem planeja tirar o irmão da prisão.", "Michael Scofield é o protagonista."]),
("Breaking Bad", ["É uma série de drama criminal.", "Um professor de química entra no mundo do crime.", "Walter White é conhecido como Heisenberg."]),
("The Vampire Diaries", ["É uma série sobrenatural.", "Há vampiros e triângulos amorosos.", "Elena, Stefan e Damon são centrais."]),
("Pretty Little Liars", ["É uma série de mistério adolescente.", "Um grupo recebe mensagens ameaçadoras.", "A identidade de A é um grande mistério."]),
("Gossip Girl", ["É uma série sobre jovens ricos de Nova York.", "Uma pessoa anônima espalha segredos.", "Serena e Blair são personagens centrais."]),
("Sex and the City", ["É uma série sobre amizade e relacionamentos.", "A história se passa em Nova York.", "Carrie Bradshaw escreve sobre amor e sexo."]),
("The Office", ["É uma série de comédia em formato documental.", "A história se passa em um escritório.", "Michael Scott é o gerente da filial."]),
("The Crown", ["É uma série dramática histórica.", "Acompanha a família real britânica.", "A Rainha Elizabeth II é a figura central."]),
("Emily em Paris", ["É uma série de comédia romântica.", "Uma americana vai trabalhar na França.", "Emily Cooper vive em Paris."]),
("Outer Banks", ["É uma série de aventura adolescente.", "Um grupo procura um tesouro.", "Os amigos são conhecidos como Pogues."]),
("Cobra Kai", ["É uma série de artes marciais.", "Retoma a rivalidade de Karate Kid.", "Daniel LaRusso e Johnny Lawrence voltam a competir."]),
("O Agente Noturno", ["É uma série de suspense.", "Um agente atende uma linha de emergência secreta.", "Peter Sutherland é o protagonista."]),
("A Grande Família", ["É uma série brasileira de comédia.", "Acompanha uma família do subúrbio.", "Lineu, Nenê, Tuco e Bebel são personagens."]),
("Sai de Baixo", ["É uma sitcom brasileira.", "A história se passa em um apartamento.", "Caco Antibes é um personagem marcante."]),
("Todo Mundo Odeia o Chris", ["É uma série de comédia.", "É inspirada na adolescência de um comediante.", "O protagonista é Chris."]),
("As Branquelas", ["É um filme de comédia.", "Dois agentes se disfarçam de socialites.", "Os irmãos Wilson viram as irmãs Wilson."]),
("Meninas Malvadas", ["É uma comédia adolescente.", "Um grupo popular domina a escola.", "Regina George lidera as Poderosas."]),
("De Repente 30", ["É uma comédia romântica.", "Uma adolescente acorda adulta.", "Jenna Rink tem 30 anos."]),
("Como Eu Era Antes de Você", ["É um drama romântico.", "Uma jovem vira cuidadora de um homem rico.", "Louisa Clark e Will Traynor são protagonistas."]),
("A Culpa é das Estrelas", ["É um drama romântico.", "Dois adolescentes se conhecem em um grupo de apoio.", "Hazel e Augustus vivem uma história de amor."]),
("Diário de uma Paixão", ["É um romance dramático.", "Um casal enfrenta obstáculos ao longo da vida.", "Noah e Allie são os protagonistas."]),
("Jogos Vorazes", ["É uma saga distópica.", "Jovens são escolhidos para uma competição.", "Katniss Everdeen é conhecida como a garota em chamas."]),
("Piratas do Caribe", ["É uma franquia de aventura.", "A história envolve navios e maldições.", "Jack Sparrow é um capitão excêntrico."]),
("Missão Impossível", ["É uma franquia de espionagem e ação.", "O protagonista realiza missões perigosas.", "Ethan Hunt é interpretado por Tom Cruise."]),
("John Wick", ["É uma franquia de ação.", "Um ex-assassino volta ao mundo do crime.", "O personagem principal é conhecido como Baba Yaga."]),
("Pantera Negra", ["É um filme de super-herói.", "A história se passa em Wakanda.", "T'Challa é o rei e herói."]),
("Vingadores", ["É uma franquia de super-heróis.", "Heróis se unem para salvar o mundo.", "Homem de Ferro, Thor e Capitão América fazem parte."]),
("Deadpool", ["É um filme de super-herói com humor ácido.", "O protagonista quebra a quarta parede.", "Wade Wilson usa um uniforme vermelho."]),
("Coringa", ["É um filme de drama psicológico.", "Mostra a origem de um vilão famoso.", "Arthur Fleck se transforma no Joker."]),
("O Poderoso Chefão", ["É um clássico do cinema.", "A história acompanha uma família mafiosa.", "Don Vito Corleone é o patriarca."]),
("Forrest Gump", ["É um filme dramático.", "Um homem participa de momentos importantes da história.", "A frase famosa compara a vida a uma caixa de chocolates."]),
("Mamma Mia!", ["É um musical.", "A história se passa em uma ilha grega.", "As músicas são do grupo ABBA."]),
("Grease", ["É um musical ambientado em uma escola.", "Um casal vive um romance adolescente.", "Danny e Sandy são protagonistas."]),
("Michael Jackson", ["É conhecido como Rei do Pop.", "Seu passo de dança mais famoso é o moonwalk.", "Cantou Billie Jean e Thriller."]),
("Adele", ["É uma cantora britânica.", "É conhecida por baladas poderosas.", "Cantou Someone Like You e Hello."]),
("Billie Eilish", ["É uma cantora americana.", "Ficou conhecida por um estilo musical alternativo.", "Cantou Bad Guy."]),
("Katy Perry", ["É uma cantora americana.", "Tem hits como Roar e Firework.", "Cantou I Kissed a Girl."]),
("Miley Cyrus", ["É uma cantora e atriz americana.", "Ficou famosa em uma série do Disney Channel.", "Interpretou Hannah Montana."]),
("Selena Gomez", ["É cantora e atriz.", "Começou a carreira em produções do Disney Channel.", "Também protagoniza Only Murders in the Building."]),
("Ariana Grande", ["É uma cantora americana.", "Começou em uma série juvenil.", "Tem músicas como 7 rings e thank u, next."]),
("Madonna", ["É uma cantora conhecida como Rainha do Pop.", "Tem uma carreira de várias décadas.", "Cantou Like a Prayer e Vogue."]),
("Rita Lee", ["É uma cantora brasileira.", "Fez parte dos Mutantes.", "É conhecida como Rainha do Rock Brasileiro."]),
("Ivete Sangalo", ["É uma cantora brasileira.", "É muito associada ao Carnaval da Bahia.", "Cantou Festa e Sorte Grande."]),
("Ludmilla", ["É uma cantora brasileira.", "Transita entre funk, pop e pagode.", "Cantou Maldivas e Cheguei."]),
("Luísa Sonza", ["É uma cantora brasileira.", "Começou publicando covers na internet.", "Lançou o álbum Escândalo Íntimo."]),
("Pabllo Vittar", ["É uma cantora brasileira.", "Tem hits de pop e funk.", "Cantou K.O. e Amor de Que."]),
("Marília Mendonça", ["Foi uma cantora brasileira.", "Era um dos maiores nomes do sertanejo.", "Ficou conhecida como Rainha da Sofrência."]),
("Gusttavo Lima", ["É um cantor sertanejo brasileiro.", "É conhecido como Embaixador.", "Cantou Balada e Apelido Carinhoso."]),
("Luan Santana", ["É um cantor sertanejo brasileiro.", "Ficou famoso ainda jovem.", "Cantou Meteoro."]),
("Alok", ["É um DJ brasileiro.", "É conhecido internacionalmente pela música eletrônica.", "Um de seus hits é Hear Me Now."]),
("BTS", ["É um grupo musical sul-coreano.", "Tem uma enorme base de fãs chamada ARMY.", "Lançou músicas como Dynamite e Butter."]),
("Blackpink", ["É um grupo feminino sul-coreano.", "Tem quatro integrantes.", "Jisoo, Jennie, Rosé e Lisa."]),
("Imagine Dragons", ["É uma banda americana de rock.", "Tem músicas como Believer e Demons.", "O vocalista é Dan Reynolds."]),
("Coldplay", ["É uma banda britânica.", "Tem músicas como Yellow e Viva la Vida.", "Chris Martin é o vocalista."]),
("Maroon 5", ["É uma banda americana.", "Tem hits como Sugar e Memories.", "Adam Levine é o vocalista."]),
("Shawn Mendes", ["É um cantor canadense.", "Ficou conhecido por vídeos na internet.", "Cantou Treat You Better e Stitches."]),
("Niall Horan", ["É um cantor irlandês.", "Já fez parte de uma boy band famosa.", "Foi integrante do One Direction."]),
("Louis Tomlinson", ["É um cantor britânico.", "Já integrou uma boy band.", "Foi um dos cinco integrantes do One Direction."]),
("Harry Styles", ["É um cantor e ator britânico.", "Já fez parte de uma boy band.", "Cantou As It Was e Watermelon Sugar."]),
("Neymar", ["É um jogador de futebol brasileiro.", "Já jogou no Barcelona e no PSG.", "É conhecido pela camisa 10 da Seleção."]),
("Cristiano Ronaldo", ["É um jogador de futebol português.", "É conhecido pela sigla CR7.", "Jogou no Real Madrid e no Manchester United."]),
("Lionel Messi", ["É um jogador de futebol argentino.", "Ganhou a Copa do Mundo de 2022.", "É frequentemente chamado de Pulga."]),
("Fone de ouvido", ["É um acessório eletrônico.", "Pode ser com fio ou sem fio.", "É usado para ouvir áudio sem alto-falante."]),
("Ventilador", ["É um eletrodoméstico.", "Ajuda a movimentar o ar.", "Tem hélices que giram."]),
("Liquidificador", ["É um eletrodoméstico de cozinha.", "Mistura e tritura alimentos.", "Tem um copo com lâminas."]),
("Escova de dentes", ["É um objeto de higiene pessoal.", "É usada todos os dias.", "Ajuda a limpar os dentes."]),
("Guarda-chuva", ["É usado em dias chuvosos.", "Pode abrir e fechar.", "Protege a pessoa da chuva."]),
("Mochila", ["É um acessório para carregar coisas.", "Normalmente tem alças para os ombros.", "Estudantes usam para levar materiais."]),
("Passaporte", ["É um documento.", "É usado em viagens internacionais.", "Registra a identidade e viagens do viajante."]),
("Bicicleta", ["É um meio de transporte.", "Normalmente tem duas rodas.", "Anda com pedaladas."]),
("Elevador", ["É um equipamento de transporte vertical.", "É comum em prédios.", "Leva pessoas entre andares."]),
("Abacaxi", ["É uma fruta tropical.", "Tem casca áspera e coroa de folhas.", "É conhecido pelo sabor doce e ácido."]),
("Morango", ["É uma fruta vermelha.", "Tem pequenas sementes na parte de fora.", "É muito usado em sobremesas."]),
("Açaí", ["É um alimento muito popular no Brasil.", "É servido gelado e pode ter acompanhamentos.", "É feito de um fruto roxo da Amazônia."]),
("Coxinha", ["É um salgado brasileiro.", "Tem massa e recheio.", "Geralmente tem formato de gota e frango."]),
("Brigadeiro", ["É um doce brasileiro.", "Leva leite condensado e chocolate.", "É enrolado em granulado."]),
("Sushi", ["É um prato de origem japonesa.", "Pode levar arroz e peixe.", "É servido em pequenas porções enroladas ou moldadas."]),
("Pipoca", ["É um lanche comum em cinemas.", "Pode ser doce ou salgada.", "É feita com milho que estoura no calor."]),
("Capivara", ["É um animal sul-americano.", "Gosta de ficar perto da água.", "É o maior roedor do mundo."]),
("Pinguim", ["É uma ave que não voa.", "Vive em regiões frias e também temperadas.", "Nada muito bem."]),
("Polvo", ["É um animal marinho.", "Tem grande inteligência.", "Possui oito braços."]),
("Coruja", ["É uma ave.", "Costuma ser associada à sabedoria.", "Tem olhos grandes voltados para a frente."]),
("Canguru", ["É um animal da Austrália.", "Se locomove dando saltos.", "A fêmea carrega o filhote em uma bolsa."]),
("Astronauta", ["É uma profissão ligada à exploração espacial.", "Precisa de treinamento especial.", "Viaja para o espaço."]),
("Veterinário", ["É uma profissão da área da saúde.", "Cuida de animais.", "Pode atender cães e gatos."]),
("Bombeiro", ["É uma profissão de emergência.", "Atua em incêndios e resgates.", "Usa caminhão e mangueira em muitas ocorrências."]),
("Arquiteto", ["É uma profissão ligada a projetos.", "Planeja espaços e construções.", "Desenha plantas de casas e edifícios."]),
("Fotógrafo", ["É uma profissão artística.", "Registra momentos e imagens.", "Trabalha com câmera."])
]

EMOJIS = [
("Titanic","🚢❤️🧊",["É um filme romântico.","A história envolve um navio.","Jack e Rose são os protagonistas."]),
("Harry Potter","⚡🧙‍♂️🏰",["É uma saga de fantasia.","Há uma escola de magia.","O protagonista tem uma cicatriz."]),
("Frozen","❄️👭👑",["É uma animação musical.","A história acompanha duas irmãs.","Elsa e Anna."]),
("Homem-Aranha","🕷️🕸️🧑",["É um super-herói.","Ele lança teias.","Peter Parker."]),
("O Rei Leão","🦁👑🌅",["É uma animação.","A história se passa na savana.","Simba."]),
("Bob Esponja","🧽🍍🌊",["É um desenho.","O personagem mora no mar.","Fenda do Biquíni."]),
("Barbie","👱‍♀️💖🏠",["É uma personagem famosa.","Tem um mundo cor-de-rosa.","É uma boneca."]),
("Stranger Things","🚲👾🔦",["É uma série de suspense.","Há um mundo paralelo.","Onze."]),
("Shrek","🟢👹🫏",["É uma animação.","O personagem principal é um ogro.","Burro falante."]),
("Velozes e Furiosos","🚗💨🏁",["É uma franquia de ação.","Tem carros e corridas.","Dominic Toretto e sua família."]),
("Rihanna","☂️💎🎤",["É uma cantora.","Tem um hit com nome de objeto de chuva.","Umbrella."]),
("Taylor Swift","🧣🕛🎤",["É uma cantora.","Fez a The Eras Tour.","Swifties."]),
("Minecraft","🟩⛏️🧱",["É um videogame.","O cenário é feito de blocos.","Creeper."]),
("Divertida Mente","🧠😊😡",["É uma animação.","Fala sobre sentimentos.","Alegria e Tristeza."]),
("Procurando Nemo","🐠🌊🔎",["É uma animação.","Um peixe está desaparecido.","Dory ajuda na busca."]),
("Dua Lipa","🎤💃✨",["É uma cantora.","Tem o hit Levitating.","Seu nome tem duas palavras."]),
("Naruto","🍥🥷🦊",["É um anime.","O protagonista é um ninja.","Sonha em ser Hokage."]),
("Round 6","🦑🔺⭕",["É uma série sul-coreana.","Os participantes jogam por dinheiro.","Tem jogos infantis perigosos na trama."]),
("Moana","🌊🛶🌺",["É uma animação da Disney.","A protagonista viaja pelo oceano.","Maui é seu companheiro."]),
("Peppa Pig","🐷🌧️👧",["É um desenho infantil.","A personagem é um animal.","Uma porquinha cor-de-rosa."]),
("Friends","🛋️☕👫",["É uma sitcom.","Acompanha seis amigos.","O café Central Perk é importante."]),
("Game of Thrones","🐉⚔️👑",["É uma série de fantasia.","Há uma disputa pelo poder.","Dragões e o Trono de Ferro."]),
("Shakira","💃🐺🎤",["É uma cantora colombiana.","É conhecida por dançar.","Cantou Hips Don't Lie."]),
("Bruno Mars","🎩🎸🕺",["É um cantor.","Tem vários hits dançantes.","Cantou Uptown Funk."]),
("O Diabo Veste Prada","👠👗😈",["É um filme.","O tema é o mundo da moda.","Miranda Priestly é a chefe."]),
("Jurassic Park","🦖🌴🚙",["É uma franquia de aventura.","Há um parque temático.","Dinossauros."]),
("Matrix","💊🕶️💻",["É ficção científica.","A realidade é uma simulação.","Neo e as pílulas coloridas."]),
("Avatar","🔵🌌🌳",["É ficção científica.","A história se passa em Pandora.","Os Na'vi são azuis."]),
("One Direction","👬🎤1️⃣",["É uma boy band.","Começou com cinco integrantes.","Harry, Zayn, Niall, Liam e Louis."]),
("Lady Gaga","👑🎭🎤",["É uma cantora e atriz.","Tem o hit Bad Romance.","Também atuou em Nasce Uma Estrela."]),
("A Pequena Sereia","🧜‍♀️🐚🌊",["É uma animação da Disney.","A protagonista vive no fundo do mar.","Ariel é a personagem principal."]),
("Aladdin","🧞‍♂️🪔🏜️",["É uma animação da Disney.","Um jovem encontra algo mágico.","Um gênio sai de uma lâmpada."]),
("Mulan","⚔️🐉🌸",["É uma animação inspirada em uma lenda.","A protagonista entra no exército disfarçada.","Mulan protege sua família e seu país."]),
("Enrolados","👸💇‍♀️🏮",["É uma animação de conto de fadas.","A protagonista tem cabelos longos.","Rapunzel conhece Flynn Rider."]),
("A Bela e a Fera","🌹🏰🫖",["É um clássico da Disney.","Uma jovem vai morar em um castelo.","Uma rosa encantada é importante."]),
("Monstros S.A.","👹🚪⚡",["É uma animação da Pixar.","Monstros trabalham em uma empresa.","Sulley e Mike são os protagonistas."]),
("Up: Altas Aventuras","🏠🎈👴",["É uma animação da Pixar.","Um senhor faz uma viagem especial.","Uma casa voa com balões."]),
("Os Incríveis","🦸‍♀️🦸‍♂️👨‍👩‍👧‍👦",["É uma animação sobre uma família.","Os personagens têm superpoderes.","A família Parr é de heróis."]),
("Ratatouille","🐭👨‍🍳🇫🇷",["É uma animação da Pixar.","A história se passa em Paris.","Um ratinho quer ser chef."]),
("Carros","🚗🏁⚡",["É uma animação da Pixar.","Os personagens são veículos.","Relâmpago McQueen é o protagonista."]),
("Viva: A Vida é uma Festa","💀🎸🌼",["É uma animação sobre família e música.","A história visita o mundo dos mortos.","Miguel conhece Héctor."]),
("Coraline","🚪🧵👁️",["É uma animação de fantasia sombria.","Uma menina encontra uma passagem secreta.","A Outra Mãe tem olhos de botão."]),
("A Era do Gelo","🦣🐿️❄️",["É uma franquia de animação.","A história acompanha animais pré-históricos.","Scrat persegue uma noz."]),
("Kung Fu Panda","🐼🥋🍜",["É uma animação de artes marciais.","O protagonista é um panda.","Po se torna o Dragão Guerreiro."]),
("Como Treinar o Seu Dragão","🐉🧑‍🦰🌌",["É uma franquia de animação.","Um jovem faz amizade com uma criatura voadora.","Soluço e Banguela."]),
("One Piece","🏴‍☠️🍖⛵",["É um anime de piratas.","O protagonista quer achar um tesouro.","Luffy quer ser o Rei dos Piratas."]),
("Pokémon","⚡🐭🔴",["É uma franquia de jogos e desenhos.","Treinadores capturam criaturas.","Pikachu é um dos personagens mais conhecidos."]),
("Sailor Moon","🌙🎀✨",["É um anime de garotas mágicas.","A protagonista luta pela justiça.","Usagi se transforma na guerreira lunar."]),
("Death Note","📓🍎👹",["É um anime de suspense.","Um caderno tem poderes sobrenaturais.","Light Yagami encontra o caderno."]),
("Attack on Titan","🧱🗡️👹",["É um anime de ação.","A humanidade vive atrás de muralhas.","Eren enfrenta titãs."]),
("Euphoria","💜🎭📱",["É uma série dramática adolescente.","Acompanha jovens e seus conflitos.","Zendaya interpreta Rue."]),
("The Big Bang Theory","🧪🛋️🚀",["É uma sitcom.","Acompanha amigos cientistas.","Sheldon Cooper é um protagonista."]),
("Modern Family","👨‍👩‍👧‍👦🏡😂",["É uma série de comédia.","Acompanha diferentes núcleos familiares.","Jay, Gloria, Phil e Claire."]),
("Prison Break","🔓🚔🧩",["É uma série de suspense.","Um homem planeja uma fuga.","Michael Scofield quer salvar o irmão."]),
("Breaking Bad","🧪💵🚐",["É uma série de drama criminal.","Um professor de química entra no crime.","Walter White vira Heisenberg."]),
("The Vampire Diaries","🧛‍♂️🩸🌙",["É uma série sobrenatural.","Há vampiros e romances.","Elena, Stefan e Damon."]),
("Pretty Little Liars","📱🤫🎀",["É uma série de mistério adolescente.","Amigas recebem mensagens ameaçadoras.","A pessoa anônima é chamada A."]),
("Gossip Girl","📱👠🏙️",["É uma série sobre jovens ricos.","Segredos são publicados por uma pessoa anônima.","Serena e Blair."]),
("The Office","🏢📄😂",["É uma série de comédia.","A história se passa em um escritório.","Michael Scott é o gerente."]),
("Emily em Paris","🇫🇷🗼👠",["É uma comédia romântica.","Uma americana vai trabalhar na França.","Emily vive em Paris."]),
("Outer Banks","🏝️🗺️💰",["É uma série de aventura adolescente.","Um grupo procura um tesouro.","Os amigos são chamados Pogues."]),
("As Branquelas","👱‍♀️👱‍♀️🚓",["É um filme de comédia.","Dois agentes fazem um disfarce.","Os irmãos Wilson se passam por socialites."]),
("Meninas Malvadas","💅👛👑",["É uma comédia adolescente.","Um grupo popular manda na escola.","Regina George lidera as Poderosas."]),
("De Repente 30","🎂👗🕰️",["É uma comédia romântica.","Uma adolescente acorda adulta.","Jenna Rink tem 30 anos."]),
("A Culpa é das Estrelas","💙🌌📖",["É um drama romântico.","Dois jovens se conhecem em um grupo.","Hazel e Augustus."]),
("Jogos Vorazes","🏹🔥🐦",["É uma saga distópica.","Jovens participam de uma competição.","Katniss é a garota em chamas."]),
("Piratas do Caribe","🏴‍☠️⚓🍹",["É uma franquia de aventura.","Tem navios e maldições.","Jack Sparrow é um capitão."]),
("John Wick","🐕🕴️🎯",["É uma franquia de ação.","Um ex-assassino volta à ativa.","O protagonista é conhecido como Baba Yaga."]),
("Pantera Negra","🐈‍⬛👑🌍",["É um filme de super-herói.","A história se passa em Wakanda.","T'Challa é o herói."]),
("Vingadores","🛡️⚡🦾",["É uma franquia de super-heróis.","Heróis se unem para salvar o mundo.","Homem de Ferro, Thor e Capitão América."]),
("Deadpool","🔴⚔️🤪",["É um filme de super-herói com humor.","O protagonista fala com o público.","Wade Wilson usa vermelho."]),
("O Poderoso Chefão","🤵🍊🎩",["É um clássico do cinema.","Acompanha uma família mafiosa.","Don Vito Corleone."]),
("Mamma Mia!","🇬🇷💃🎶",["É um musical.","A história se passa em uma ilha grega.","As músicas são do ABBA."]),
("Grease","🕺💄🏫",["É um musical escolar.","Um casal vive um romance adolescente.","Danny e Sandy."]),
("Michael Jackson","🕺🧤🌙",["É conhecido como Rei do Pop.","Seu passo de dança é o moonwalk.","Cantou Thriller."]),
("Adele","🎤💔🎹",["É uma cantora britânica.","É conhecida por baladas.","Cantou Hello e Someone Like You."]),
("Billie Eilish","🖤🕷️🎧",["É uma cantora americana.","Tem um estilo alternativo.","Cantou Bad Guy."]),
("Katy Perry","🎤🎆🍬",["É uma cantora americana.","Tem hits como Roar e Firework.","Cantou I Kissed a Girl."]),
("Miley Cyrus","🎤⭐🦋",["É uma cantora e atriz.","Ficou famosa em uma série juvenil.","Interpretou Hannah Montana."]),
("Selena Gomez","🎤🌹📺",["É cantora e atriz.","Começou no Disney Channel.","Atua em Only Murders in the Building."]),
("Ariana Grande","🎤☁️💍",["É uma cantora americana.","Começou em uma série juvenil.","Cantou 7 rings."]),
("Madonna","👑🎤💃",["É conhecida como Rainha do Pop.","Tem carreira de várias décadas.","Cantou Vogue e Like a Prayer."]),
("Rita Lee","🎸🇧🇷🌹",["É uma cantora brasileira.","Fez parte dos Mutantes.","É a Rainha do Rock Brasileiro."]),
("Ivete Sangalo","🎤🎉🇧🇷",["É uma cantora brasileira.","É muito associada ao Carnaval.","Cantou Festa."]),
("Ludmilla","🎤💃🇧🇷",["É uma cantora brasileira.","Canta pop, funk e pagode.","Cantou Cheguei e Maldivas."]),
("Luísa Sonza","🎤💔✨",["É uma cantora brasileira.","Começou com covers na internet.","Lançou Escândalo Íntimo."]),
("Pabllo Vittar","👑🎤💃",["É uma cantora brasileira.","É também drag performer.","Cantou K.O."]),
("Marília Mendonça","🎤💔🌻",["Foi uma cantora brasileira.","Era destaque no sertanejo.","Era chamada Rainha da Sofrência."]),
("Gusttavo Lima","🎤🤠🍻",["É um cantor sertanejo.","É conhecido como Embaixador.","Cantou Balada."]),
("Luan Santana","🎤🌠🇧🇷",["É um cantor sertanejo.","Ficou famoso ainda jovem.","Cantou Meteoro."]),
("Alok","🎧🎛️🌈",["É um DJ brasileiro.","Trabalha com música eletrônica.","Tem o hit Hear Me Now."]),
("BTS","💜🎤7️⃣",["É um grupo sul-coreano.","Os fãs são chamados ARMY.","Cantou Dynamite e Butter."]),
("Blackpink","🖤💗🎤",["É um grupo feminino sul-coreano.","Tem quatro integrantes.","Jisoo, Jennie, Rosé e Lisa."]),
("Imagine Dragons","🐉🎸🔥",["É uma banda americana.","Tem hits como Believer.","Dan Reynolds é o vocalista."]),
("Coldplay","🌈🎹🎆",["É uma banda britânica.","Tem músicas como Yellow.","Chris Martin é o vocalista."]),
("Maroon 5","🎤🍬🎸",["É uma banda americana.","Tem hits como Sugar.","Adam Levine é o vocalista."]),
("Shawn Mendes","🎸🎤🇨🇦",["É um cantor canadense.","Ficou conhecido na internet.","Cantou Stitches."]),
("Neymar","⚽🇧🇷🔟",["É um jogador brasileiro.","Já jogou no Barcelona e no PSG.","É conhecido pela camisa 10."]),
("Cristiano Ronaldo","⚽🇵🇹7️⃣",["É um jogador português.","É conhecido pela sigla CR7.","Jogou no Real Madrid."]),
("Lionel Messi","⚽🇦🇷🏆",["É um jogador argentino.","Ganhou a Copa do Mundo de 2022.","É chamado de Pulga."]),
("Coxinha","🍗🥟🇧🇷",["É um salgado brasileiro.","Tem recheio e massa.","Geralmente leva frango."]),
("Brigadeiro","🍫🥄🇧🇷",["É um doce brasileiro.","Leva leite condensado e chocolate.","É coberto com granulado."]),
("Sushi","🍣🍚🇯🇵",["É um prato japonês.","Pode levar arroz e peixe.","É servido em pequenas porções."]),
("Açaí","🫐🥣❄️",["É um alimento muito popular no Brasil.","É servido gelado.","É feito de um fruto roxo."]),
("Capivara","🦫🌿💧",["É um animal sul-americano.","Gosta de água.","É o maior roedor do mundo."]),
("Pinguim","🐧🧊🌊",["É uma ave que não voa.","Nada muito bem.","É conhecido por andar balançando."]),
("Polvo","🐙🌊🧠",["É um animal marinho.","É muito inteligente.","Tem oito braços."]),
("Coruja","🦉🌙📚",["É uma ave.","É associada à sabedoria.","Tem olhos grandes."]),
("Canguru","🦘🇦🇺🌿",["É um animal da Austrália.","Se locomove aos saltos.","A fêmea tem uma bolsa."]),
("Astronauta","👩‍🚀🚀🌕",["É uma profissão.","Exige treinamento especial.","Viaja para o espaço."]),
("Veterinário","🐶🐱🩺",["É uma profissão da saúde.","Cuida de animais.","Pode atender cães e gatos."]),
("Bombeiro","🚒🔥🧑‍🚒",["É uma profissão de emergência.","Atua em incêndios e resgates.","Usa caminhão e mangueira."]),
("Fotógrafo","📷🖼️🌅",["É uma profissão artística.","Registra momentos.","Trabalha com câmera."])
]

# Perguntas de Verdade adaptadas para grupo. As perguntas explícitas foram
# suavizadas para evitar exposição íntima, pressão ou conteúdo inadequado em grupos mistos.
TRUTHS = [
"Qual foi a situação mais vergonhosa que você já viveu?",
"Qual foi a maior mentira que contou para escapar de um compromisso?",
"Quem do grupo você escolheria para uma viagem de última hora?",
"Qual mania sua mais irrita as pessoas?",
"Qual foi a paixão mais inesperada que já teve?",
"Qual foi a mensagem que mais se arrependeu de enviar?",
"Qual foi a coisa mais infantil que fez recentemente?",
"Qual foi o maior mico que pagou na frente de alguém que queria impressionar?",
"Qual música você ama, mas tem vergonha de admitir?",
"Qual foi a desculpa mais esfarrapada que já inventou?",
"Se pudesse trocar de vida com alguém por um dia, quem seria?",
"Qual foi a compra mais inútil que já fez?",
"Qual hábito estranho você tem quando está sozinho?",
"Qual foi a maior aventura que já viveu?",
"Quem do grupo seria o pior colega de quarto?",
"Quem do grupo você chamaria para resolver um problema?",
"Qual famoso você acha bonito?",
"Qual personagem fictício seria seu par perfeito?",
"Qual foi o encontro mais estranho que já teve?",
"Qual foi a maior vergonha que já passou na escola ou no trabalho?",
"Você já fingiu gostar de um presente?",
"Qual foi a coisa mais boba que já fez por ciúmes?",
"Qual segredo engraçado da sua infância pode contar?",
"Qual apelido você já teve e não gostava?",
"Se tivesse que apagar um aplicativo do celular para sempre, qual seria?",
"Qual foi a maior confusão em que se meteu sem querer?",
"Qual pessoa famosa você gostaria de conhecer para jantar?",
"Qual foi a última coisa que pesquisou e teria vergonha de mostrar?",
"Qual talento inútil você gostaria de ter?",
"Qual foi a maior gafe que cometeu por não prestar atenção?",
"Qual seria seu reality show ideal?",
"Se pudesse voltar a um dia da sua vida, qual escolheria?",
"Qual personagem de filme ou série mais parece com você?",
"Qual foi a coisa mais corajosa que já fez?",
"Qual foi a pior desculpa que alguém já deu para você?",
"Qual seria seu primeiro gasto se ganhasse na loteria?",
"Qual é uma opinião sua que quase ninguém do grupo compartilha?",
"Qual foi a maior surpresa que já recebeu?",
"Você já stalkeou alguém nas redes sociais?",
"Qual foi a coisa mais engraçada que aconteceu com você em uma festa?",
"Quem do grupo sobreviveria melhor em uma ilha deserta?",
"Qual é uma coisa que você nunca faria nem por muito dinheiro?",
"Qual foi a última vez que ficou com vergonha de si mesmo?",
"Se pudesse dominar uma habilidade instantaneamente, qual seria?",
"Qual foi a situação em que você mais tentou não rir?",
"Qual seria seu nome artístico?",
"Qual foi a coisa mais espontânea que já fez?",
"Qual é um medo bobo que você tem?",
"Se sua vida fosse uma série, qual seria o título?",
"Qual foi a maior loucura que já fez com amigos?",
"Qual foi a coisa mais romântica que alguém já fez por você?",
"Você tem um tipo específico de pessoa por quem costuma se interessar?",
"Qual seria sua viagem romântica dos sonhos?",
"Você acha mais atraente alguém descontraído ou muito entusiasmado?",
"Qual foi o período mais curto em que ficou solteiro(a)?",
"Qual é o momento ideal para dizer 'eu te amo'?",
"Você ainda guarda carinho por algum ex?",
"Qual foi a pior cantada que já funcionou com você?",
"Qual foi a atitude mais ousada que já tomou para conquistar alguém?",
"Onde você considera que começa uma traição?",
"Você já teve uma paixão por alguém que sabia que não deveria?",
"Quem é sua paixão fictícia de livro, série ou videogame?",
"Qual foi o sinal mais óbvio de interesse que você demorou para perceber?",
"O que você considera irresistível em alguém?",
"Quem foi sua primeira paixão, real ou fictícia?",
"Você prefere algo casual ou um romance sério?",
"Qual é sua linguagem do amor?",
"Você já teve um amor não correspondido?",
"Qual característica sua você considera mais atraente?",
"Qual é uma ideia errada que as pessoas costumam ter sobre você?",
"Quando foi a última vez que alguém fez você corar?",
"Você já teve um relacionamento de idas e vindas?",
"Quando gosta de alguém, como costuma demonstrar?",
"Qual é um prazer secreto e inofensivo que você tem?",
"Qual é a melhor maneira de flertar com alguém?",
"O que faz você perder o interesse imediatamente?",
"Qual foi o pior primeiro encontro que já teve?",
"Qual foi a cantada mais ruim que alguém já usou com você?",
"Qual personagem de desenho lembra alguém do grupo?",
"Qual foi o motivo mais bobo pelo qual já terminou um relacionamento?",
"Qual foi o período mais longo que ficou solteiro(a)?",
"Em uma escala de 1 a 10, como você avalia suas habilidades de beijo?",
"Você já se apaixonou à primeira vista?",
"Você já teve um romance durante uma viagem?",
"O que uma pessoa pode fazer que parece normal, mas você acha muito atraente?",
"Você acha mais atraente uma pessoa tímida ou confiante?",
"Qual é sua melhor cantada?",
"Você namoraria alguém do trabalho?",
"Qual celebridade considera muito atraente?",
"Qual foi o lugar mais romântico em que já esteve?",
"Qual seria seu encontro ideal?",
"Você já nadou sem roupa?",
"Você já ficou nu(a) em público por acidente ou brincadeira?",
"Qual é a pessoa mais inesperada por quem já teve uma queda?",
"Você mentiria para alguém querido para não magoá-lo?",
"Qual característica mais valoriza em um parceiro?",
"Você já teve um relacionamento casual? Como foi?",
"Já achou algum personagem fictício estranhamente atraente?",
"Você considera assistir a conteúdo adulto uma traição?",
"Você já leu um romance erótico?",
"Você prefere demonstrações de carinho discretas ou intensas?",
"Qual música combina com um clima romântico?",
"Qual é a coisa mais sexy que alguém pode fazer sem perceber?",
"Você já beijou alguém em uma festa e se arrependeu?",
"Você já foi flagrado(a) em um momento constrangedor?",
"Você prefere roupas estilosas, lingerie ou um visual natural?",
"Você já enviou uma mensagem flertando e se arrependeu?",
"Qual foi a melhor mensagem carinhosa que já recebeu?",
"Qual foi a coisa mais boba que já disse tentando flertar?",
"Você já realizou uma fantasia romântica ou de encontro?",
"Qual foi a maior diferença de idade em um relacionamento que já teve?",
"Qual é a coisa mais inusitada que já fez para impressionar alguém?",
"Você já se masturbou e alguém quase flagrou você?",
"Você já teve um encontro em um lugar inusitado?",
"Você prefere tomar a iniciativa ou que a outra pessoa tome?",
"Qual foi a situação mais constrangedora que já viveu em um encontro?",
"Você já traiu ou foi traído(a)? Se quiser, conte como lidou com isso.",
"Você acredita que é possível continuar amigo de um ex?",
"Qual é seu maior sinal de alerta em um relacionamento?",
"Qual é seu maior sinal verde em um relacionamento?",
"Qual é um limite que nunca abriria mão em uma relação?",
"Você prefere carinho em público ou só em particular?",
"Qual é a coisa mais ousada que já fez em uma festa?",
"Você já teve uma paixão por alguém do seu círculo de amigos?",
"Qual foi a experiência de encontro mais inesperada que já teve?",
"Você já fingiu estar ocupado(a) para não responder alguém?",
"Qual é uma pergunta que você tem vergonha de fazer sobre relacionamentos?"
]

DARES = [
"Imite uma pessoa famosa até alguém adivinhar quem é.",
"Cante um refrão como se estivesse em uma ópera.",
"Dance por 20 segundos sem música.",
"Fale por uma rodada inteira com voz de desenho animado.",
"Faça uma propaganda dramática de um objeto que esteja perto.",
"Imite um animal escolhido pelo grupo.",
"Conte uma história inventada em que apareçam três palavras escolhidas pelo grupo.",
"Faça uma pose de capa de revista por 10 segundos.",
"Tente falar um trava-língua três vezes rapidamente.",
"Faça uma declaração de amor para um objeto.",
"Imite sua reação ao ganhar na loteria.",
"Cante uma música conhecida sem falar as palavras, usando apenas 'lá'.",
"Faça uma dancinha criada na hora.",
"Fale uma frase difícil com a língua para fora.",
"Descreva seu dia como se fosse uma narração de futebol.",
"Imite um apresentador de televisão anunciando o próximo jogador.",
"Faça mímica de um filme para o grupo adivinhar.",
"Fique 20 segundos sem sorrir enquanto o grupo tenta fazer você rir.",
"Fale seu nome como se estivesse recebendo um prêmio.",
"Faça uma imitação de alguém tentando acordar cedo.",
"Invente um jingle para o grupo.",
"Diga o alfabeto pulando uma letra sim e outra não.",
"Faça uma pose de estátua e mantenha por 15 segundos.",
"Fale como robô até sua próxima vez.",
"Finja que está em uma entrevista de emprego para ser astronauta.",
"Faça uma cena de novela mexicana com muito drama.",
"Imite um gato pedindo comida.",
"Escolha uma música e faça playback por 20 segundos.",
"Fale três elogios sinceros para pessoas diferentes do grupo.",
"Invente um apelido divertido para si mesmo.",
"Faça uma narração épica de alguém bebendo água.",
"Tente rimar quatro frases seguidas.",
"Faça uma previsão do tempo como se estivesse no jornal.",
"Finja que está vendendo um produto totalmente inútil.",
"Faça uma pose de super-herói e invente seu poder.",
"Conte uma piada; se ninguém rir, conte outra.",
"Imite alguém tentando esconder que está com sono.",
"Faça uma coreografia de cinco movimentos e ensine ao grupo.",
"Fale uma frase como vilão de desenho animado.",
"Diga rapidamente 'três pratos de trigo para três tigres tristes' três vezes.",
"Faça mímica de uma profissão.",
"Finja que está recebendo um Oscar e agradeça.",
"Invente uma notícia absurda sobre o grupo.",
"Cante Parabéns como se fosse uma música triste.",
"Faça uma entrevista imaginária com seu próprio sapato.",
"Imite uma pessoa tentando tirar uma selfie perfeita.",
"Dê uma aula de 20 segundos sobre um assunto que não domina.",
"Fale por 15 segundos sem usar a letra A.",
"Faça uma cena de suspense usando apenas expressões faciais.",
"Invente um cumprimento secreto para o grupo.",
"Faça uma cantada engraçada para um objeto.",
"Descreva alguém do grupo como se fosse personagem de novela, sem ofender.",
"Faça uma pose de modelo e desfile por alguns segundos.",
"Imite uma celebridade escolhida pelo grupo.",
"Conte uma história de terror em 20 segundos.",
"Faça um elogio criativo para três pessoas do grupo.",
"Fale uma frase romântica com voz de vilão.",
"Recrie uma cena famosa de filme usando apenas gestos.",
"Faça uma dança de comemoração como se tivesse ganhado um campeonato.",
"Finja que está dando uma entrevista depois de um show."
]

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

def clean(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)))

def gid():
    try:
        return int(GROUP_ID)
    except (TypeError, ValueError):
        return None

def draw_unique(kind, pool, limit=1):
    con = db()
    unique_pool = list({item[0]: item for item in pool}.values())
    remaining = [item for item in unique_pool if con.execute(
        "SELECT 1 FROM used_prompts WHERE kind=? AND prompt=?", (kind, item[0])
    ).fetchone() is None]
    if not remaining:
        con.execute("DELETE FROM used_prompts WHERE kind=?", (kind,))
        remaining = unique_pool
    chosen = random.sample(remaining, min(limit, len(remaining)))
    con.executemany("INSERT OR IGNORE INTO used_prompts(kind,prompt) VALUES(?,?)",
                    [(item[0], item[0]) for item in chosen])
    con.commit()
    con.close()
    return chosen

games = {}
vd_games = {}
anon_wait = set()

async def group_send(text, **kwargs):
    if bot_app and gid():
        await bot_app.bot.send_message(chat_id=gid(), text=text, **kwargs)

def game_key(chat_id):
    return str(chat_id)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎮 Bot do Ícarus!\n\n"
        "Use os comandos no grupo:\n"
        "/palavras — adivinhe palavras\n"
        "/emoji — adivinhe pelos emojis\n"
        "/vd — Verdade ou Desafio\n"
        "/dica — receber uma dica\n"
        "/pular — trocar o tema atual\n"
        "/placar — ranking\n"
        "/anonimo — enviar recado anônimo pelo privado\n"
        "/ajuda — ver os comandos."
    )

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎲 JOGOS DO ÍCARUS\n"
        "/palavras — começa Adivinhe as Palavras\n"
        "/emoji — começa Adivinhe pelos Emojis\n"
        "/vd — entra ou inicia Verdade ou Desafio\n"
        "/dica — nas palavras revela letras; nos emojis revela uma pista\n"
        "/pular — pula o tema inteiro e escolhe outro\n"
        "/vd_sair — sai da lista do Verdade ou Desafio\n"
        "/placar — ranking geral\n"
        "/anonimo — envia recado privado para o grupo.\n\n"
        "Pontuação das adivinhações: 30, 20, 10 ou 5 pontos."
    )

async def anonimo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        await update.message.reply_text("Para mandar recado anônimo, abra meu privado e use /anonimo.")
        return
    anon_wait.add(update.effective_user.id)
    await update.message.reply_text("✉️ Escreva agora seu recado. Vou publicar no grupo sem mostrar seu nome.")

async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg or not msg.text:
        return
    uid = update.effective_user.id
    if update.effective_chat.type == "private" and uid in anon_wait:
        anon_wait.discard(uid)
        if not gid():
            await msg.reply_text("Ainda falta configurar o GRUPO_ID no Render.")
            return
        try:
            await bot_app.bot.send_message(chat_id=gid(), text="✉️ Correio anônimo:\n\n" + msg.text)
            await msg.reply_text("Recado enviado ao grupo! ❤️")
        except Exception:
            anon_wait.add(uid)
            await msg.reply_text("Não consegui publicar. Confira se o bot está no grupo e pode enviar mensagens.")
        return
    if update.effective_chat.type not in ("group", "supergroup"):
        return
    key = game_key(update.effective_chat.id)
    game = games.get(key)
    if not game or not game["active"]:
        return
    item = game["items"][game["index"]]
    if clean(msg.text) == clean(item["answer"]):
        points = [30, 20, 10, 5][min(game["hints"], 3)]
        add_score(update.effective_user, points)
        await msg.reply_text(
            f"🎉 {update.effective_user.full_name} acertou {item['answer']}! +{points} pontos."
        )
        game["index"] += 1
        game["hints"] = 0
        await show_question(update.effective_chat.id)

def theme_for(name):
    n = clean(name)
    if any(x in n for x in ["microondas", "fone", "ventilador", "liquidificador", "escova", "guardachuva", "mochila", "passaporte", "bicicleta", "elevador"]):
        return "Objetos e cotidiano"
    if any(x in n for x in ["pizza", "chocolate", "abacaxi", "morango", "acai", "coxinha", "brigadeiro", "sushi", "pipoca"]):
        return "Comidas e bebidas"
    if any(x in n for x in ["girafa", "golfinho", "capivara", "pinguim", "polvo", "coruja", "canguru"]):
        return "Animais"
    if any(x in n for x in ["dentista", "astronauta", "veterinario", "bombeiro", "arquiteto", "fotografo"]):
        return "Profissões"
    if any(x in n for x in ["naruto", "pikachu", "dragonball", "onepiece", "demonslayer", "sailormoon", "deathnote", "attackontitan", "pokemon"]):
        return "Animes e desenhos japoneses"
    if any(x in n for x in ["justinbieber", "rihanna", "beyonce", "taylorswift", "zaynmalik", "weeknd", "anitta", "dua", "shakira", "brunomars", "ladygaga", "edsheeran", "onedirection", "michaeljackson", "adele", "billieeilish", "katyperry", "miley", "selenagomez", "ariana", "madonna", "ritalee", "ivete", "ludmilla", "luisasonza", "pabllo", "marilia", "gusttavo", "luansantana", "alok", "bts", "blackpink", "imaginedragons", "coldplay", "maroon", "shawn", "niall", "louis", "harrystyles", "neymar", "cristiano", "messi"]):
        return "Cantores, bandas e famosos"
    if any(x in n for x in ["friends", "strangerthings", "wandinha", "walkingdead", "lacasadepapel", "bridgerton", "greysanatomy", "round6", "euphoria", "bigbang", "modernfamily", "prisonbreak", "breakingbad", "vampirediaries", "prettylittleliars", "gossipgirl", "sexandthecity", "theoffice", "thecrown", "emilyemparis", "outerbanks", "cobrakai", "agentenoturno", "grandefamilia", "saidebaixo", "tod mundo", "chaves", "avenidabrasil", "chiquititas"]):
        return "Séries e novelas"
    if any(x in n for x in ["harrypotter", "titanic", "velozes", "meuprimeiroamor", "wicked", "asbranquelas", "meninasmalvadas", "derepente30", "culpaedasestrelas", "diariodeumapaixao", "jogosvorazes", "piratas", "missaoimpossivel", "johnwick", "panteranegra", "vingadores", "deadpool", "coringa", "poderosochefao", "forrestgump", "mammamia", "grease", "diabovesteprada", "jurassic", "matrix", "avatar"]):
        return "Filmes"
    return "Animações e personagens"

def grouped_pool(kind):
    source = WORDS if kind == "words" else EMOJIS
    groups = {}
    for item in source:
        groups.setdefault(theme_for(item[0]), []).append(item)
    return groups

def choose_theme(kind, previous=None):
    groups = grouped_pool(kind)
    choices = [name for name, items in groups.items() if len(items) >= 3 and name != previous]
    if not choices:
        choices = [name for name, items in groups.items() if name != previous]
    return random.choice(choices) if choices else random.choice(list(groups))

def mask(answer):
    return " ".join("_" if c.isalpha() else c for c in answer)

def reveal_letters(answer, count):
    chars = list(answer)
    positions = [i for i, c in enumerate(chars) if c.isalpha()]
    # Ordem fixa: cada dica mantém as letras já reveladas e acrescenta outras.
    reveal = set(positions[:min(count, len(positions))])
    return " ".join(c if not c.isalpha() or i in reveal else "_" for i, c in enumerate(chars))

def make_items(kind, theme):
    groups = grouped_pool(kind)
    source = groups[theme]
    chosen = draw_unique(f"{kind}:{theme}", source, 10)
    if kind == "words":
        return [{"answer": x[0], "clues": x[1], "display": mask(x[0])} for x in chosen]
    return [{"answer": x[0], "clues": x[2], "display": x[1]} for x in chosen]

async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE, kind):
    if update.effective_chat.type not in ("group", "supergroup"):
        await update.message.reply_text("Esse jogo funciona dentro do grupo. 😊")
        return
    key = game_key(update.effective_chat.id)
    if games.get(key, {}).get("active"):
        await update.message.reply_text("Já tem uma rodada em andamento! Use /dica ou /pular.")
        return
    theme = choose_theme(kind)
    items = make_items(kind, theme)
    games[key] = {
        "active": True, "kind": kind, "theme": theme, "previous_theme": theme,
        "items": items, "index": 0, "hints": 0
    }
    count = len(items)
    title = "🔤 ADIVINHE AS PALAVRAS" if kind == "words" else "🧩 ADIVINHE PELOS EMOJIS"
    await update.message.reply_text(
        f"{title}\nTema: {theme}\nEsta sequência tem {count} desafios.\n"
        "Sem dicas: 30 pontos. 1 dica: 20; 2 dicas: 10; 3 dicas: 5."
    )
    await show_question(update.effective_chat.id)

async def show_question(chat_id):
    game = games.get(game_key(chat_id))
    if not game:
        return
    if game["index"] >= len(game["items"]):
        game["active"] = False
        await bot_app.bot.send_message(chat_id=chat_id, text="🏁 Fim da sequência! Use /placar para conferir o ranking.")
        return
    item = game["items"][game["index"]]
    n = game["index"] + 1
    total = len(game["items"])
    await bot_app.bot.send_message(
        chat_id=chat_id,
        text=f"Tema: {game['theme']}\nDesafio {n}/{total}\n{item['display']}\n\nQual é a resposta?"
    )

async def palavras(update, context):
    await start_quiz(update, context, "words")

async def emoji(update, context):
    await start_quiz(update, context, "emoji")

async def dica(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = game_key(update.effective_chat.id)
    game = games.get(key)
    if not game or not game["active"]:
        await update.message.reply_text("Não há desafio ativo. Comece com /palavras ou /emoji.")
        return
    game["hints"] = min(3, game["hints"] + 1)
    item = game["items"][game["index"]]
    if game["kind"] == "words":
        # Revela letras progressivamente, mantendo as letras já reveladas.
        alpha_count = sum(c.isalpha() for c in item["answer"])
        amount = max(1, round(alpha_count * game["hints"] / 4))
        amount = min(alpha_count, amount)
        clue = reveal_letters(item["answer"], amount)
        await update.message.reply_text(f"🔤 Letras reveladas ({game['hints']}/3): {clue}")
    else:
        clue = item["clues"][game["hints"] - 1]
        await update.message.reply_text(f"💡 Dica {game['hints']}/3: {clue}")

async def pular(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = game_key(update.effective_chat.id)
    game = games.get(key)
    if not game or not game["active"]:
        await update.message.reply_text("Não há desafio ativo.")
        return
    old_theme = game["theme"]
    await update.message.reply_text(f"⏭️ Tema '{old_theme}' encerrado. Ninguém recebe pontos pelos desafios não respondidos.")
    new_theme = choose_theme(game["kind"], previous=old_theme)
    game["theme"] = new_theme
    game["previous_theme"] = new_theme
    game["items"] = make_items(game["kind"], new_theme)
    game["index"] = 0
    game["hints"] = 0
    await update.message.reply_text(f"🎲 Novo tema: {new_theme}!")
    await show_question(update.effective_chat.id)

async def placar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    con = db()
    rows = con.execute("SELECT name,points FROM scores ORDER BY points DESC,name ASC LIMIT 10").fetchall()
    con.close()
    if not rows:
        await update.message.reply_text("Ainda não há pontos. Vamos jogar! 🎮")
        return
    lines = ["🏆 RANKING GERAL"]
    for i, (name, points) in enumerate(rows, 1):
        lines.append(f"{i}. {name} — {points} pontos")
    await update.message.reply_text("\n".join(lines))

async def vd_entrar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type not in ("group", "supergroup"):
        await update.message.reply_text("Entre pelo grupo usando /vd.")
        return
    key = game_key(update.effective_chat.id)
    state = vd_games.setdefault(key, {
        "players": {}, "used": [], "current": None, "active": False,
        "skipped": [], "waiting_choice": False
    })
    user = update.effective_user
    state["players"][user.id] = user.full_name
    await update.message.reply_text(f"🙋 {user.full_name} entrou! Participantes: {len(state['players'])}.")
    if len(state["players"]) >= 2 and not state["active"]:
        state["active"] = True
        state["used"] = []
        state["skipped"] = []
        await update.message.reply_text("🎲 Verdade ou Desafio começou automaticamente!")
        await vd_next(update.effective_chat.id)

async def vd_sair(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = game_key(update.effective_chat.id)
    state = vd_games.get(key)
    if state:
        state["players"].pop(update.effective_user.id, None)
        if state.get("current") == update.effective_user.id:
            state["current"] = None
    await update.message.reply_text("Você saiu da lista do Verdade ou Desafio.")

async def vd_next(chat_id):
    state = vd_games.get(game_key(chat_id))
    if not state:
        return
    active_players = list(state["players"])
    available = [u for u in active_players if u not in state["used"]]
    if not available:
        state["used"] = []
        available = active_players[:]
    if not available:
        state["active"] = False
        state["current"] = None
        await bot_app.bot.send_message(chat_id=chat_id, text="A brincadeira foi encerrada porque não há participantes.")
        return
    state["current"] = random.choice(available)
    state["used"].append(state["current"])
    state["waiting_choice"] = True
    name = state["players"][state["current"]]
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("💬 Verdade", callback_data="vd:truth"),
        InlineKeyboardButton("🔥 Desafio", callback_data="vd:dare")
    ], [InlineKeyboardButton("⏭️ Pular pessoa", callback_data="vd:skip")]])
    await bot_app.bot.send_message(chat_id=chat_id, text=f"🎯 Vez de {name}! Escolha Verdade ou Desafio:", reply_markup=kb)

async def vd_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    state = vd_games.get(game_key(query.message.chat_id))
    if not state or not state["active"]:
        return
    action = query.data.split(":")[1]
    if action == "skip":
        skipped_id = state.get("current")
        await query.edit_message_reply_markup(reply_markup=None)
        await query.message.reply_text("⏭️ Pessoa pulada. Vamos para a próxima!")
        await vd_next(query.message.chat_id)
        return
    if query.from_user.id != state.get("current") or not state.get("waiting_choice"):
        await query.answer("Só a pessoa escolhida pode selecionar.", show_alert=True)
        return
    pool = TRUTHS if action == "truth" else DARES
    prompt_kind = "vd_truth" if action == "truth" else "vd_dare"
    prompt = draw_unique(prompt_kind, [(x, []) for x in pool], 1)[0][0]
    label = "VERDADE" if action == "truth" else "DESAFIO"
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Concluí", callback_data="vd:done"),
        InlineKeyboardButton("⏭️ Pular rodada", callback_data="vd:roundskip")
    ]])
    state["waiting_choice"] = False
    await query.edit_message_text(f"{label}: {prompt}", reply_markup=keyboard)

async def vd_finish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    state = vd_games.get(game_key(query.message.chat_id))
    if not state or not state["active"] or query.from_user.id != state.get("current"):
        await query.answer("Só a pessoa escolhida pode concluir ou pular.", show_alert=True)
        return
    await query.edit_message_reply_markup(reply_markup=None)
    if query.data == "vd:done":
        await query.message.reply_text("Boa! Próxima pessoa. 🎉")
    else:
        await query.message.reply_text("Rodada pulada. Tudo bem! Próxima pessoa.")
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
        await bot_app.stop()
        await bot_app.shutdown()

app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health():
    return {"ok": True, "service": "bot-do-icarus"}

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
    bot_app.add_handler(CallbackQueryHandler(vd_button, pattern=r"^vd:(truth|dare|skip)$"))
    bot_app.add_handler(CallbackQueryHandler(vd_finish, pattern=r"^vd:(done|roundskip)$"))
    bot_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))
