import random

R = random.randint


def _mk(enunciado, certa, candidatas, explicacao):
    c = str(certa)
    erradas = []
    for x in candidatas:
        x = str(x)
        if x != c and x not in erradas:
            erradas.append(x)
    if len(erradas) < 3:
        try:
            base = int(c)
        except ValueError:
            return None
        k = 1
        while len(erradas) < 3 and k < 30:
            x = str(base + k * 7)
            if x != c and x not in erradas:
                erradas.append(x)
            k += 1
    if len(erradas) < 3:
        return None
    return {"enunciado": enunciado, "certa": c, "erradas": erradas[:3], "explicacao": explicacao}


def m1_porcentagem():
    p = random.choice([10, 15, 20, 25, 30, 40, 50, 60, 75])
    n = R(2, 25) * 20
    a = n * p // 100
    return _mk(f"Quanto é {p}% de {n}?", a, [a + 10, a - 5 if a > 5 else a + 15, a * 2, n - a],
               f"{p}% de {n} = {n} × {p}/100 = {a}.")


def m1_regra_de_tres():
    a, u = R(2, 6), R(3, 9)
    c = a + R(2, 8)
    v = c * u
    return _mk(f"{a} cadernos custam R$ {a * u}. Quanto custam {c} cadernos, ao mesmo preço?", f"R$ {v}",
               [f"R$ {v + u}", f"R$ {v - u}", f"R$ {a * u + c}", f"R$ {v + 2 * u}"],
               f"Cada caderno custa R$ {u}; {c} × {u} = {v}.")


def m1_desconto():
    p = R(3, 20) * 20
    d = random.choice([10, 20, 25, 30])
    f, x = p * (100 - d) // 100, p * d // 100
    return _mk(f"Um produto de R$ {p} tem desconto de {d}%. Qual o preço final?", f"R$ {f}",
               [f"R$ {x}", f"R$ {p - d}", f"R$ {p + x}", f"R$ {f + 10}"],
               f"Desconto de R$ {x}; {p} − {x} = {f}.")


def m2_area_retangulo():
    a = R(3, 12)
    b = a + R(1, 6)
    return _mk(f"Qual a área de um retângulo de {a} m por {b} m?", f"{a * b} m²",
               [f"{2 * (a + b)} m²", f"{a + b} m²", f"{a * b + a} m²", f"{a * b - b} m²"],
               f"Área = {a} × {b} = {a * b} m².")


def m2_area_triangulo():
    b, h = 2 * R(2, 9), R(3, 10)
    r = b * h // 2
    return _mk(f"Qual a área de um triângulo de base {b} cm e altura {h} cm?", f"{r} cm²",
               [f"{b * h} cm²", f"{b + h} cm²", f"{r + b} cm²", f"{r + h} cm²"],
               f"Área = base × altura ÷ 2 = {r} cm².")


def m2_volume_caixa():
    a, b, c = R(2, 6), R(2, 6) + 1, R(2, 5)
    v = a * b * c
    return _mk(f"Qual o volume de uma caixa de {a} m × {b} m × {c} m?", f"{v} m³",
               [f"{a * b + c} m³", f"{a + b + c} m³", f"{2 * (a * b + b * c + a * c)} m³", f"{v + a} m³"],
               f"Volume = {a} × {b} × {c} = {v} m³.")


def m2_perimetro_retangulo():
    a = R(3, 12)
    b = a + R(1, 6)
    p = 2 * (a + b)
    return _mk(f"Qual o perímetro de um retângulo de lados {a} m e {b} m?", f"{p} m",
               [f"{a * b} m", f"{a + b} m", f"{p + a} m", f"{p - b} m"],
               f"Perímetro = 2 × ({a} + {b}) = {p} m.")



def m3_equacao_1grau():
    x, a, b = R(1, 12), R(2, 9), R(1, 15)
    c = a * x + b
    return _mk(f"Resolva {a}x + {b} = {c}. Quanto vale x?", x, [x + 1, x + 2, c - b, x + 3],
               f"{a}x = {c - b}, então x = {x}.")


def m3_funcao_afim():
    a, b, k = R(2, 6), R(1, 9), R(2, 9)
    r = a * k + b
    return _mk(f"Se f(x) = {a}x + {b}, quanto vale f({k})?", r, [a * k - b, (a + b) * k, a + b + k, r + a],
               f"f({k}) = {a}·{k} + {b} = {r}.")


def m3_custo_fixo_variavel():
    f, v, h = R(2, 9) * 10, R(2, 9) * 5, R(2, 8)
    r = f + v * h
    return _mk(f"Uma oficina cobra R$ {f} fixos mais R$ {v} por hora. Quanto custa um serviço de {h} horas?", f"R$ {r}",
               [f"R$ {v * h}", f"R$ {f + v + h}", f"R$ {f * h + v}", f"R$ {r + v}"],
               f"{f} + {v} × {h} = {r}.")



def m4_media():
    while True:
        n = [R(4, 10) for _ in range(4)]
        if sum(n) % 4 == 0:
            break
    s = sum(n)
    m = s // 4
    return _mk(f"As notas de um aluno são {', '.join(map(str, n))}. Qual a média?", m, [m + 1, m - 1, s, m + 2],
               f"Soma {s} ÷ 4 = {m}.")


def m4_probabilidade():
    while True:
        r, a = R(2, 6), R(2, 6)
        if r != a:
            break
    return _mk(f"Uma urna tem {r} bolas vermelhas e {a} azuis. Qual a probabilidade de sortear uma vermelha?",
               f"{r}/{r + a}", [f"{a}/{r + a}", f"{r}/{a}", f"{r + 1}/{r + a}"],
               f"Casos favoráveis {r} em {r + a} possíveis.")


def m4_mediana():
    n = random.sample(range(1, 21), 5)
    s = sorted(n)
    return _mk(f"Qual a mediana de {', '.join(map(str, n))}?", s[2], [s[1], s[3], s[0], s[4]],
               f"Ordenando ({', '.join(map(str, s))}), o valor central é {s[2]}.")



def m5_pa_termo():
    a, r, n = R(1, 9), R(2, 6), R(6, 15)
    v = a + (n - 1) * r
    return _mk(f"Numa PA de primeiro termo {a} e razão {r}, qual é o {n}º termo?", v, [a + n * r, v - r, a * n, v + r],
               f"aₙ = a₁ + (n − 1)·r = {a} + {n - 1}·{r} = {v}.")


def m5_soma_impares():
    n = R(4, 12)
    return _mk(f"Qual a soma dos {n} primeiros números naturais ímpares?", n * n,
               [n * 2, n * (n + 1), n * n - 1, n * n + n], f"A soma dos n primeiros ímpares é n² = {n * n}.")



def m6_permutacao():
    n = R(3, 6)
    f = 1
    for i in range(2, n + 1):
        f *= i
    return _mk(f"De quantas formas {n} pessoas podem formar uma fila?", f, [n * n, n * (n - 1), f + n, f * 2],
               f"Permutação: {n}! = {f}.")


def m6_combinacao():
    n = R(4, 10)
    c = n * (n - 1) // 2
    return _mk(f"De quantas formas se escolhem 2 representantes entre {n} alunos, sem importar a ordem?", c,
               [n * (n - 1), n * 2, c + n], f"C({n},2) = {n}·{n - 1} ÷ 2 = {c}.")


def m6_principio_multiplicativo():
    a, b = R(3, 7), R(2, 6)
    return _mk(f"Uma lanchonete tem {a} sanduíches e {b} bebidas. Quantas combinações de 1 sanduíche e 1 bebida existem?",
               a * b, [a + b, a * b - a, 2 * (a + b), a * b + b], f"Princípio multiplicativo: {a} × {b} = {a * b}.")


_TERNAS = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (6, 8, 10), (9, 12, 15), (7, 24, 25)]


def m7_hipotenusa():
    a, b, c = random.choice(_TERNAS)
    return _mk(f"Num triângulo retângulo, os catetos medem {a} e {b}. Quanto mede a hipotenusa?", c,
               [a + b, c + 1, c - 1, b * 2], f"{a}² + {b}² = {c}².")


def m7_escada():
    a, b, c = random.choice(_TERNAS[:4])
    return _mk(f"Uma escada de {c} m encosta numa parede, com a base a {a} m dela. Que altura ela alcança?", f"{b} m",
               [f"{c - a} m", f"{b + 1} m", f"{c + a} m"], f"Altura² = {c}² − {a}², logo altura = {b} m.")


REGISTRO = {f.__name__: f for f in (
    m1_porcentagem, m1_regra_de_tres, m1_desconto,
    m2_area_retangulo, m2_area_triangulo, m2_volume_caixa, m2_perimetro_retangulo,
    m3_equacao_1grau, m3_funcao_afim, m3_custo_fixo_variavel,
    m4_media, m4_probabilidade, m4_mediana,
    m5_pa_termo, m5_soma_impares,
    m6_permutacao, m6_combinacao, m6_principio_multiplicativo,
    m7_hipotenusa, m7_escada)}


def nova_equacao():
    
    x, a, b = R(-9, 9), R(2, 9), R(-10, 10)
    return f"{a}x {'−' if b < 0 else '+'} {abs(b)} = {a * x + b}", x
