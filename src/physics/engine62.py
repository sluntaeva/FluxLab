"""Вариант 62. Префиксы d, t, g, s, b соответствуют листам книги по порядку."""
import math


def calculate(**inputs):
    """Переопределение исходных данных по адресу, например calculate(C8=5500)."""
    result = {}
    d_C6 = result["d_C6"] = 62  # Вариант
    d_C7 = result["d_C7"] = float(inputs.pop("C7", 73))  # Мощность Ne
    d_C8 = result["d_C8"] = float(inputs.pop("C8", 5700))  # Обороты nN
    d_C9 = result["d_C9"] = float(inputs.pop("C9", 10.9))  # Степень сжатия
    d_C10 = result["d_C10"] = float(inputs.pop("C10", 4))  # Число цилиндров
    d_C11 = result["d_C11"] = float(inputs.pop("C11", 4))  # Тактность
    d_C12 = result["d_C12"] = float(inputs.pop("C12", 0.97))  # Коэффициент α
    d_C13 = result["d_C13"] = float(inputs.pop("C13", 0.855))  # Углерод C
    d_C14 = result["d_C14"] = float(inputs.pop("C14", 0.145))  # Водород H
    d_C15 = result["d_C15"] = float(inputs.pop("C15", 0))  # Кислород O
    d_C16 = result["d_C16"] = float(inputs.pop("C16", 44))  # Теплота сгорания Hu
    d_C17 = result["d_C17"] = float(inputs.pop("C17", 115))  # Молекулярная масса топлива
    d_C18 = result["d_C18"] = float(inputs.pop("C18", 82))  # Диаметр прототипа
    d_C19 = result["d_C19"] = float(inputs.pop("C19", 75.6))  # Ход прототипа
    d_C28 = result["d_C28"] = float(inputs.pop("C28", 0.461))  # Коэффициент K
    d_C30 = result["d_C30"] = float(inputs.pop("C30", 0.1))  # Давление p0 = pk
    d_C31 = result["d_C31"] = float(inputs.pop("C31", 293))  # Температура T0 = Tk
    d_C32 = result["d_C32"] = float(inputs.pop("C32", 287))  # Газовая постоянная воздуха
    d_C33 = result["d_C33"] = float(inputs.pop("C33", 10))  # Подогрев ΔT
    d_C34 = result["d_C34"] = float(inputs.pop("C34", 1000))  # Температура остаточных газов Tr
    d_C35 = result["d_C35"] = float(inputs.pop("C35", 1.1))  # Отношение pr/p0
    d_C36 = result["d_C36"] = float(inputs.pop("C36", 3))  # Сопротивление β² + ξ
    d_C37 = result["d_C37"] = float(inputs.pop("C37", 87))  # Скорость впуска ω
    d_C39 = result["d_C39"] = float(inputs.pop("C39", 1.37))  # Показатель сжатия n1
    d_C41 = result["d_C41"] = float(inputs.pop("C41", 0.91))  # Использование теплоты ξz
    d_C43 = result["d_C43"] = float(inputs.pop("C43", 1.27))  # Показатель расширения n2
    d_C45 = result["d_C45"] = float(inputs.pop("C45", 0.95))  # Полнота диаграммы φ
    d_C46 = result["d_C46"] = float(inputs.pop("C46", 0.034))  # Потери: A
    d_C47 = result["d_C47"] = float(inputs.pop("C47", 0.0113))  # Потери: B
    d_C49 = result["d_C49"] = float(inputs.pop("C49", 82))  # Принятый диаметр D
    d_C50 = result["d_C50"] = float(inputs.pop("C50", 77))  # Принятый ход S
    d_C52 = result["d_C52"] = float(inputs.pop("C52", 0.45))  # Коэффициент охлаждения c
    d_C54 = result["d_C54"] = float(inputs.pop("C54", 0.85))  # α при 800 об/мин
    t_C76 = result["t_C76"] = 10  # Допуск по методике
    g_B6 = result["g_B6"] = 0
    g_B7 = result["g_B7"] = 0.05
    g_B8 = result["g_B8"] = 0.1
    g_B9 = result["g_B9"] = 0.15
    g_B10 = result["g_B10"] = 0.2
    g_B11 = result["g_B11"] = 0.25
    g_B12 = result["g_B12"] = 0.3
    g_B13 = result["g_B13"] = 0.35
    g_B14 = result["g_B14"] = 0.4
    g_B15 = result["g_B15"] = 0.45
    g_B16 = result["g_B16"] = 0.5
    g_B17 = result["g_B17"] = 0.55
    g_B18 = result["g_B18"] = 0.6
    g_B19 = result["g_B19"] = 0.65
    g_B20 = result["g_B20"] = 0.7
    g_B21 = result["g_B21"] = 0.75
    g_B22 = result["g_B22"] = 0.8
    g_B23 = result["g_B23"] = 0.85
    g_B24 = result["g_B24"] = 0.9
    g_B25 = result["g_B25"] = 0.95
    g_B26 = result["g_B26"] = 1
    s_B6 = result["s_B6"] = 800
    s_B7 = result["s_B7"] = 1500
    s_B8 = result["s_B8"] = 2200
    s_B9 = result["s_B9"] = 2900
    s_B10 = result["s_B10"] = 3600
    s_B11 = result["s_B11"] = 4300
    s_B12 = result["s_B12"] = 5000
    d_C53 = result["d_C53"] = 0.64+(d_C8-4000)*(0.66-0.64)/(7000-4000)  # Показатель охлаждения m
    s_B13 = result["s_B13"] = d_C8
    s_B14 = result["s_B14"] = 1.1*d_C8
    s_I7 = result["s_I7"] = d_C12
    s_I8 = result["s_I8"] = d_C12
    s_I9 = result["s_I9"] = d_C12
    s_I10 = result["s_I10"] = d_C12
    s_I11 = result["s_I11"] = d_C12
    s_I12 = result["s_I12"] = d_C12
    s_I13 = result["s_I13"] = d_C12
    s_I14 = result["s_I14"] = d_C12
    t_C6 = result["t_C6"] = (d_C13/12+d_C14/4-d_C15/32)/0.21  # L0
    t_C7 = result["t_C7"] = (8/3*d_C13+8*d_C14-d_C15)/0.23  # l0
    t_C10 = result["t_C10"] = d_C19/d_C18  # S/D
    t_C84 = result["t_C84"] = d_C19/1000*d_C8/30  # Скорость поршня по прототипу
    b_C20 = result["b_C20"] = d_C31-273  # t0
    t_C45 = result["t_C45"] = d_C30*10**6/(d_C32*d_C31)  # Плотность воздуха
    t_C47 = result["t_C47"] = d_C35*d_C30  # Давление pr
    t_C12 = result["t_C12"] = d_C39  # Показатель сжатия n1
    t_C13 = result["t_C13"] = d_C43  # Показатель расширения n2
    t_C90 = result["t_C90"] = d_C49  # Принятый диаметр
    t_C91 = result["t_C91"] = d_C50  # Принятый ход
    s_I6 = result["s_I6"] = d_C54
    s_C6 = result["s_C6"] = s_B6/d_C8
    s_C7 = result["s_C7"] = s_B7/d_C8
    s_C8 = result["s_C8"] = s_B8/d_C8
    s_C9 = result["s_C9"] = s_B9/d_C8
    s_C10 = result["s_C10"] = s_B10/d_C8
    s_C11 = result["s_C11"] = s_B11/d_C8
    s_C12 = result["s_C12"] = s_B12/d_C8
    s_C13 = result["s_C13"] = s_B13/d_C8
    s_C14 = result["s_C14"] = s_B14/d_C8
    t_C9 = result["t_C9"] = d_C12*t_C6+1/d_C17  # Горючая смесь M1
    t_C33 = result["t_C33"] = 2*(1-d_C12)*0.21*t_C6/(1+d_C28)  # CO
    t_C37 = result["t_C37"] = 0.79*d_C12*t_C6  # N2
    t_C65 = result["t_C65"] = 119950*(1-d_C12)*t_C6  # Потеря теплоты ΔHu
    t_C8 = result["t_C8"] = d_C12*t_C7  # Фактический воздух
    t_C85 = result["t_C85"] = d_C46+d_C47*t_C84  # Механические потери
    b_C22 = result["b_C22"] = 20.6+0.002638*b_C20  # cv воздуха при t0
    t_C46 = result["t_C46"] = d_C36*d_C37**2/2*t_C45*10**-6  # Потеря давления Δpa
    g_R45 = result["g_R45"] = t_C47
    g_R46 = result["g_R46"] = t_C47
    g_K48 = result["g_K48"] = t_C47
    t_C92 = result["t_C92"] = t_C91/t_C90  # Фактическое S/D
    t_C93 = result["t_C93"] = d_C10*math.pi*t_C90**2*t_C91/4/10**6  # Уточнённый литраж
    t_C94 = result["t_C94"] = t_C91*d_C8/30000  # Уточнённая скорость поршня
    t_C34 = result["t_C34"] = d_C13/12-t_C33  # CO2
    t_C35 = result["t_C35"] = d_C28*t_C33  # H2
    t_C39 = result["t_C39"] = d_C13/12+d_C14/2+t_C37  # Проверка M2 по формуле (19)
    b_C9 = result["b_C9"] = d_C52*d_C10*(d_C49/10)**(1+2*d_C53)*d_C8**d_C53/d_C12*(d_C16*1000-t_C65)/(d_C16*1000)  # Охлаждение Qw
    t_C14 = result["t_C14"] = d_C30-t_C46  # Давление pa
    t_C104 = result["t_C104"] = t_C93/d_C10  # Рабочий объём цилиндра
    t_C95 = result["t_C95"] = (t_C94/t_C84-1)*100  # Изменение скорости
    t_C96 = result["t_C96"] = d_C46+d_C47*t_C94  # Уточнённые механические потери
    t_C36 = result["t_C36"] = d_C14/2-t_C35  # H2O
    t_C16 = result["t_C16"] = t_C14*d_C9**t_C12  # Давление pc
    t_C48 = result["t_C48"] = (d_C31+d_C33)/d_C34*t_C47/(d_C9*t_C14-t_C47)  # Коэффициент остаточных газов γr
    t_C50 = result["t_C50"] = d_C31/(d_C31+d_C33)/(d_C9-1)/d_C30*(d_C9*t_C14-t_C47)  # Коэффициент наполнения ηv
    g_Q45 = result["g_Q45"] = t_C14
    g_Q46 = result["g_Q46"] = t_C14
    g_K49 = result["g_K49"] = t_C14
    g_C6 = result["g_C6"] = t_C104/(d_C9-1)+g_B6*t_C104
    g_C7 = result["g_C7"] = t_C104/(d_C9-1)+g_B7*t_C104
    g_C8 = result["g_C8"] = t_C104/(d_C9-1)+g_B8*t_C104
    g_C9 = result["g_C9"] = t_C104/(d_C9-1)+g_B9*t_C104
    g_C10 = result["g_C10"] = t_C104/(d_C9-1)+g_B10*t_C104
    g_C11 = result["g_C11"] = t_C104/(d_C9-1)+g_B11*t_C104
    g_C12 = result["g_C12"] = t_C104/(d_C9-1)+g_B12*t_C104
    g_C13 = result["g_C13"] = t_C104/(d_C9-1)+g_B13*t_C104
    g_C14 = result["g_C14"] = t_C104/(d_C9-1)+g_B14*t_C104
    g_C15 = result["g_C15"] = t_C104/(d_C9-1)+g_B15*t_C104
    g_C16 = result["g_C16"] = t_C104/(d_C9-1)+g_B16*t_C104
    g_C17 = result["g_C17"] = t_C104/(d_C9-1)+g_B17*t_C104
    g_C18 = result["g_C18"] = t_C104/(d_C9-1)+g_B18*t_C104
    g_C19 = result["g_C19"] = t_C104/(d_C9-1)+g_B19*t_C104
    g_C20 = result["g_C20"] = t_C104/(d_C9-1)+g_B20*t_C104
    g_C21 = result["g_C21"] = t_C104/(d_C9-1)+g_B21*t_C104
    g_C22 = result["g_C22"] = t_C104/(d_C9-1)+g_B22*t_C104
    g_C23 = result["g_C23"] = t_C104/(d_C9-1)+g_B23*t_C104
    g_C24 = result["g_C24"] = t_C104/(d_C9-1)+g_B24*t_C104
    g_C25 = result["g_C25"] = t_C104/(d_C9-1)+g_B25*t_C104
    g_C26 = result["g_C26"] = t_C104/(d_C9-1)+g_B26*t_C104
    t_C38 = result["t_C38"] = (t_C33+t_C34+t_C35+t_C36+t_C37)  # Итого M2
    t_C15 = result["t_C15"] = (d_C31+d_C33+t_C48*d_C34)/(1+t_C48)  # Температура Ta
    t_C49 = result["t_C49"] = t_C48*t_C9  # Количество остаточных газов Mr
    t_C66 = result["t_C66"] = (d_C16*1000-t_C65)/(t_C9*(1+t_C48))  # Теплота рабочей смеси
    g_D6 = result["g_D6"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C6)**t_C12
    g_J45 = result["g_J45"] = g_C6
    g_P45 = result["g_P45"] = g_C6
    g_G46 = result["g_G46"] = g_C6
    g_J46 = result["g_J46"] = g_C6
    g_G47 = result["g_G47"] = g_C6
    g_J48 = result["g_J48"] = g_C6
    g_J49 = result["g_J49"] = g_C6
    g_D7 = result["g_D7"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C7)**t_C12
    g_D8 = result["g_D8"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C8)**t_C12
    g_D9 = result["g_D9"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C9)**t_C12
    g_D10 = result["g_D10"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C10)**t_C12
    g_D11 = result["g_D11"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C11)**t_C12
    g_D12 = result["g_D12"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C12)**t_C12
    g_D13 = result["g_D13"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C13)**t_C12
    g_D14 = result["g_D14"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C14)**t_C12
    g_D15 = result["g_D15"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C15)**t_C12
    g_D16 = result["g_D16"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C16)**t_C12
    g_D17 = result["g_D17"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C17)**t_C12
    g_D18 = result["g_D18"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C18)**t_C12
    g_D19 = result["g_D19"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C19)**t_C12
    g_D20 = result["g_D20"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C20)**t_C12
    g_D21 = result["g_D21"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C21)**t_C12
    g_D22 = result["g_D22"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C22)**t_C12
    g_D23 = result["g_D23"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C23)**t_C12
    g_D24 = result["g_D24"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C24)**t_C12
    g_D25 = result["g_D25"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C25)**t_C12
    g_D26 = result["g_D26"] = t_C14*(t_C104*d_C9/(d_C9-1)/g_C26)**t_C12
    g_G45 = result["g_G45"] = g_C26
    g_M45 = result["g_M45"] = g_C26
    g_M46 = result["g_M46"] = g_C26
    g_P46 = result["g_P46"] = g_C26
    g_G48 = result["g_G48"] = g_C26
    t_C40 = result["t_C40"] = t_C38-t_C39  # Расхождение
    t_C44 = result["t_C44"] = t_C38/t_C9  # Коэффициент μ0
    t_C67 = result["t_C67"] = (t_C33*0.00143+t_C34*0.003349+t_C35*0.001758+t_C36*0.004438+t_C37*0.001457)/t_C38  # Коэффициент a для cv(z)=b+a*tz
    t_C68 = result["t_C68"] = (t_C33*22.49+t_C34*39.123+t_C35*19.678+t_C36*26.67+t_C37*21.951)/t_C38  # Коэффициент b
    t_C17 = result["t_C17"] = t_C15*d_C9**(t_C12-1)  # Температура Tc
    g_K45 = result["g_K45"] = g_D6
    g_H46 = result["g_H46"] = g_D6
    g_H45 = result["g_H45"] = g_D26
    g_N46 = result["g_N46"] = g_D26
    t_C64 = result["t_C64"] = (t_C44+t_C48)/(1+t_C48)  # Действительный коэффициент μ
    t_C53 = result["t_C53"] = t_C17-273  # Температура tc
    t_C54 = result["t_C54"] = 20.6+0.002638*t_C53  # Теплоёмкость свежей смеси
    t_C57 = result["t_C57"] = 20.597+0.00267*t_C53  # cv CO при tc
    t_C58 = result["t_C58"] = 27.941+0.019*t_C53-0.000005487*t_C53**2  # cv CO2 при tc
    t_C59 = result["t_C59"] = 20.684+0.000206*t_C53+0.000000588*t_C53**2  # cv H2 при tc
    t_C60 = result["t_C60"] = 24.953+0.005359*t_C53  # cv H2O при tc
    t_C61 = result["t_C61"] = 20.398+0.0025*t_C53  # cv N2 при tc
    t_C62 = result["t_C62"] = (t_C33*t_C57+t_C34*t_C58+t_C35*t_C59+t_C36*t_C60+t_C37*t_C61)/t_C38  # cv остаточных газов
    t_C63 = result["t_C63"] = (t_C54+t_C48*t_C62)/(1+t_C48)  # cv рабочей смеси
    t_C69 = result["t_C69"] = d_C41*t_C66+t_C63*t_C53  # Энергия перед решением
    t_C70 = result["t_C70"] = (-t_C68+math.sqrt(t_C68**2+4*t_C67*t_C69/t_C64))/(2*t_C67)  # tz
    t_C19 = result["t_C19"] = t_C70+273  # Температура Tz
    t_C18 = result["t_C18"] = t_C16*t_C64*t_C19/t_C17  # Давление pz
    t_C21 = result["t_C21"] = t_C19/d_C9**(t_C13-1)  # Температура Tb
    t_C20 = result["t_C20"] = t_C18/d_C9**t_C13  # Давление pb
    t_C71 = result["t_C71"] = t_C18/t_C16  # Повышение давления λ
    t_C74 = result["t_C74"] = t_C21/(t_C20/t_C47)**(1/3)  # Уточнённая температура Tr
    g_E6 = result["g_E6"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C6)**t_C13
    g_E7 = result["g_E7"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C7)**t_C13
    g_E8 = result["g_E8"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C8)**t_C13
    g_E9 = result["g_E9"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C9)**t_C13
    g_E10 = result["g_E10"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C10)**t_C13
    g_E11 = result["g_E11"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C11)**t_C13
    g_E12 = result["g_E12"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C12)**t_C13
    g_E13 = result["g_E13"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C13)**t_C13
    g_E14 = result["g_E14"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C14)**t_C13
    g_E15 = result["g_E15"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C15)**t_C13
    g_E16 = result["g_E16"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C16)**t_C13
    g_E17 = result["g_E17"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C17)**t_C13
    g_E18 = result["g_E18"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C18)**t_C13
    g_E19 = result["g_E19"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C19)**t_C13
    g_E20 = result["g_E20"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C20)**t_C13
    g_E21 = result["g_E21"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C21)**t_C13
    g_E22 = result["g_E22"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C22)**t_C13
    g_E23 = result["g_E23"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C23)**t_C13
    g_E24 = result["g_E24"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C24)**t_C13
    g_E25 = result["g_E25"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C25)**t_C13
    g_E26 = result["g_E26"] = t_C20*(t_C104*d_C9/(d_C9-1)/g_C26)**t_C13
    t_C80 = result["t_C80"] = t_C16/(d_C9-1)*(t_C71/(t_C13-1)*(1-d_C9**(1-t_C13))-1/(t_C12-1)*(1-d_C9**(1-t_C12)))  # Теоретическое давление pi
    t_C75 = result["t_C75"] = abs(t_C74-d_C34)/d_C34*100  # Расхождение Tr
    b_C19 = result["b_C19"] = t_C74-273  # tr = Tr,расч − 273
    g_K46 = result["g_K46"] = g_E6
    g_H47 = result["g_H47"] = g_E6
    g_N45 = result["g_N45"] = g_E26
    g_H48 = result["g_H48"] = g_E26
    t_C81 = result["t_C81"] = d_C45*t_C80  # Действительное давление pi
    t_C77 = result["t_C77"] = "Повторить тепловой расчёт" if t_C75>t_C76 else "Расхождение в допуске"  # Проверка
    b_C21 = result["b_C21"] = (t_C33*(20.597+0.00267*b_C19)+t_C34*(27.941+0.019*b_C19-0.000005487*b_C19**2)+t_C35*(20.684+0.000206*b_C19+0.000000588*b_C19**2)+t_C36*(24.953+0.005359*b_C19)+t_C37*(20.398+0.0025*b_C19))/t_C38  # cv продуктов при tr
    t_C22 = result["t_C22"] = t_C81-t_C85  # Среднее давление pe
    t_C82 = result["t_C82"] = t_C81*d_C12*t_C7/(d_C16*t_C45*t_C50)  # Индикаторный КПД
    t_C97 = result["t_C97"] = t_C81-t_C96  # Уточнённое давление pe
    t_C25 = result["t_C25"] = 30*d_C11*d_C7/(t_C22*d_C8)  # Литраж
    t_C86 = result["t_C86"] = t_C22/t_C81  # Механический КПД
    t_C83 = result["t_C83"] = 3600/(d_C16*t_C82)  # Индикаторный расход gi
    t_C98 = result["t_C98"] = t_C97/t_C81  # Уточнённый механический КПД
    t_C101 = result["t_C101"] = t_C97*t_C93*d_C8/(30*d_C11)  # Мощность по принятым размерам
    t_C26 = result["t_C26"] = t_C25/d_C10  # Объём цилиндра Vh
    t_C23 = result["t_C23"] = t_C82*t_C86  # Эффективный КПД
    t_C99 = result["t_C99"] = t_C82*t_C98  # Уточнённый эффективный КПД
    t_C11 = result["t_C11"] = 9550*t_C101/d_C8  # Момент при расчётной мощности
    t_C102 = result["t_C102"] = (t_C101/d_C7-1)*100  # Отклонение от задания
    t_C105 = result["t_C105"] = t_C101/t_C98  # Индикаторная мощность
    s_D6 = result["s_D6"] = t_C101*s_C6*(1+s_C6-s_C6**2)
    s_D7 = result["s_D7"] = t_C101*s_C7*(1+s_C7-s_C7**2)
    s_D8 = result["s_D8"] = t_C101*s_C8*(1+s_C8-s_C8**2)
    s_D9 = result["s_D9"] = t_C101*s_C9*(1+s_C9-s_C9**2)
    s_D10 = result["s_D10"] = t_C101*s_C10*(1+s_C10-s_C10**2)
    s_D11 = result["s_D11"] = t_C101*s_C11*(1+s_C11-s_C11**2)
    s_D12 = result["s_D12"] = t_C101*s_C12*(1+s_C12-s_C12**2)
    s_D13 = result["s_D13"] = t_C101*s_C13*(1+s_C13-s_C13**2)
    s_D14 = result["s_D14"] = t_C101*s_C14*(1+s_C14-s_C14**2)
    b_C7 = result["b_C7"] = 1000*t_C101  # Полезная работа Qe
    t_C27 = result["t_C27"] = 100*(4*t_C26/(math.pi*t_C10))**(1/3)  # Диаметр D
    t_C24 = result["t_C24"] = 3600/(d_C16*t_C23)  # Расход geN
    t_C100 = result["t_C100"] = 3600/(d_C16*t_C99)  # Уточнённый расход ge
    b_C8 = result["b_C8"] = 1000*(t_C105-t_C101)  # Механические потери Qм
    s_E6 = result["s_E6"] = 9550*s_D6/s_B6
    s_H6 = result["s_H6"] = 30*d_C11*s_D6/(t_C93*s_B6)
    s_E7 = result["s_E7"] = 9550*s_D7/s_B7
    s_H7 = result["s_H7"] = 30*d_C11*s_D7/(t_C93*s_B7)
    s_E8 = result["s_E8"] = 9550*s_D8/s_B8
    s_H8 = result["s_H8"] = 30*d_C11*s_D8/(t_C93*s_B8)
    s_E9 = result["s_E9"] = 9550*s_D9/s_B9
    s_H9 = result["s_H9"] = 30*d_C11*s_D9/(t_C93*s_B9)
    s_E10 = result["s_E10"] = 9550*s_D10/s_B10
    s_H10 = result["s_H10"] = 30*d_C11*s_D10/(t_C93*s_B10)
    s_E11 = result["s_E11"] = 9550*s_D11/s_B11
    s_H11 = result["s_H11"] = 30*d_C11*s_D11/(t_C93*s_B11)
    s_E12 = result["s_E12"] = 9550*s_D12/s_B12
    s_H12 = result["s_H12"] = 30*d_C11*s_D12/(t_C93*s_B12)
    s_E13 = result["s_E13"] = 9550*s_D13/s_B13
    s_H13 = result["s_H13"] = 30*d_C11*s_D13/(t_C93*s_B13)
    s_E14 = result["s_E14"] = 9550*s_D14/s_B14
    s_H14 = result["s_H14"] = 30*d_C11*s_D14/(t_C93*s_B14)
    t_C28 = result["t_C28"] = t_C27*t_C10  # Ход S
    t_C29 = result["t_C29"] = t_C24*d_C7/1000  # Расход GT
    t_C103 = result["t_C103"] = t_C100*t_C101/1000  # Расход GT при расчётной мощности
    s_F6 = result["s_F6"] = t_C100*(1.2-1.2*s_C6+s_C6**2)
    s_F7 = result["s_F7"] = t_C100*(1.2-1.2*s_C7+s_C7**2)
    s_F8 = result["s_F8"] = t_C100*(1.2-1.2*s_C8+s_C8**2)
    s_F9 = result["s_F9"] = t_C100*(1.2-1.2*s_C9+s_C9**2)
    s_F10 = result["s_F10"] = t_C100*(1.2-1.2*s_C10+s_C10**2)
    s_F11 = result["s_F11"] = t_C100*(1.2-1.2*s_C11+s_C11**2)
    s_F12 = result["s_F12"] = t_C100*(1.2-1.2*s_C12+s_C12**2)
    s_F13 = result["s_F13"] = t_C100*(1.2-1.2*s_C13+s_C13**2)
    s_F14 = result["s_F14"] = t_C100*(1.2-1.2*s_C14+s_C14**2)
    b_C6 = result["b_C6"] = d_C16*1000*t_C103/3.6  # Подведённая теплота Q
    b_C10 = result["b_C10"] = t_C103/3.6*(t_C38*(b_C21+8.315)*b_C19-t_C9*(b_C22+8.315)*b_C20)  # С отработавшими газами Qог
    b_C11 = result["b_C11"] = t_C65*t_C103/3.6  # Неполнота сгорания Qнс
    s_G6 = result["s_G6"] = s_F6*s_D6/1000
    s_J6 = result["s_J6"] = s_H6*s_I6*t_C7*s_F6/(3600*t_C45)
    s_G7 = result["s_G7"] = s_F7*s_D7/1000
    s_J7 = result["s_J7"] = s_H7*s_I7*t_C7*s_F7/(3600*t_C45)
    s_G8 = result["s_G8"] = s_F8*s_D8/1000
    s_J8 = result["s_J8"] = s_H8*s_I8*t_C7*s_F8/(3600*t_C45)
    s_G9 = result["s_G9"] = s_F9*s_D9/1000
    s_J9 = result["s_J9"] = s_H9*s_I9*t_C7*s_F9/(3600*t_C45)
    s_G10 = result["s_G10"] = s_F10*s_D10/1000
    s_J10 = result["s_J10"] = s_H10*s_I10*t_C7*s_F10/(3600*t_C45)
    s_G11 = result["s_G11"] = s_F11*s_D11/1000
    s_J11 = result["s_J11"] = s_H11*s_I11*t_C7*s_F11/(3600*t_C45)
    s_G12 = result["s_G12"] = s_F12*s_D12/1000
    s_J12 = result["s_J12"] = s_H12*s_I12*t_C7*s_F12/(3600*t_C45)
    s_G13 = result["s_G13"] = s_F13*s_D13/1000
    s_J13 = result["s_J13"] = s_H13*s_I13*t_C7*s_F13/(3600*t_C45)
    s_G14 = result["s_G14"] = s_F14*s_D14/1000
    s_J14 = result["s_J14"] = s_H14*s_I14*t_C7*s_F14/(3600*t_C45)
    b_D6 = result["b_D6"] = b_C6/b_C6*100
    b_D7 = result["b_D7"] = b_C7/b_C6*100
    b_D8 = result["b_D8"] = b_C8/b_C6*100
    b_D9 = result["b_D9"] = b_C9/b_C6*100
    b_D10 = result["b_D10"] = b_C10/b_C6*100
    b_D11 = result["b_D11"] = b_C11/b_C6*100
    b_C12 = result["b_C12"] = b_C6-(b_C7+b_C8+b_C9+b_C10+b_C11)  # Остаточные потери Qs
    b_D12 = result["b_D12"] = b_C12/b_C6*100
    b_C13 = result["b_C13"] = (b_C7+b_C8+b_C9+b_C10+b_C11+b_C12)  # Сумма статей
    b_D13 = result["b_D13"] = b_C13/b_C6*100
    b_C14 = result["b_C14"] = b_C6-b_C13  # Невязка
    b_D14 = result["b_D14"] = b_C14/b_C6*100
    if inputs:
        raise ValueError(f"Неизвестные параметры {list(inputs)}")
    for j in range(201):
        volume = t_C104 / (d_C9 - 1) + j / 200 * t_C104
        ratio = t_C104 * d_C9 / (d_C9 - 1) / volume
        result[f"g_B{45+j}"] = volume
        result[f"g_C{45+j}"] = t_C14 * ratio**t_C12
        result[f"g_D{45+j}"] = t_C20 * ratio**t_C13
    return result


if __name__ == "__main__":
    values = calculate()
    print(f"Мощность {values['t_C101']:.3f} кВт")
    print(f"КПД {values['t_C23']:.2%}")
    print(f"Расход {values['t_C103']:.3f} кг/ч")
    print(values["t_C77"])
