# paczkomaty-wroclaw
Baza i mini-API paczkomatów InPost we Wrocławiu z analizą dostępności

Analiza dostępności w QGIS (strefy 300 m)
Celem analizy było sprawdzenie, które osiedla Wrocławia nie mają paczkomatu InPost w zasięgu 300 m dojścia.

Dane
Plik	Opis
paczkomaty.sqlite	baza SpatiaLite (EPSG:2180): warstwy osiedla (48 osiedli) i paczkomaty (655 punktów InPost)
paczkomaty_projekt.qgz	projekt QGIS z wszystkimi warstwami i trzema wydrukami map
bufor_300m.gpkg	strefa 300 m wokół paczkomatów (bufory scalone)
strefa_300m_miasto.gpkg	ta sama strefa przycięta do granic miasta (do prezentacji na mapie)
osiedla_statystyki.gpkg	osiedla z liczbą paczkomatów
osiedla_pokrycie.gpkg	osiedla z liczbą paczkomatów i % powierzchni w zasięgu 300 m
poza_zasiegiem.gpkg	obszary osiedli bez paczkomatu w promieniu 300 m
statystyki_osiedla.csv	tabela wyników dla 48 osiedli (UTF-8)
Aby otworzyć analizę: pobierz repozytorium i otwórz paczkomaty_projekt.qgz w QGIS (ścieżki do warstw są względne).

Metoda
Wczytanie warstw osiedla i paczkomaty z bazy SpatiaLite (układ PUWG 1992, EPSG:2180, jednostki w metrach).
Filtr "typ" = 'paczkomat': analizą objęto 589 paczkomatów, bez 66 PaczkoPunktów (punkty POP- w sklepach).
Bufor 300 m wokół każdego paczkomatu, z agregacją (scaleniem) nakładających się stref.
Policz punkty w poligonie: liczba paczkomatów w każdym osiedlu (NUMPOINTS).
Analiza nakładania się: powierzchnia (bufor_300m_area, m²) i odsetek powierzchni osiedla w zasięgu 300 m (bufor_300m_pc, %).
Różnica: osiedla minus strefa 300 m, czyli obszary poza zasięgiem.
Mapa ciepła (promień 500 m) do pokazania zagęszczenia paczkomatów.
3 paczkomaty leżą tuż za granicą miasta. Pozostawiono je w analizie, bo obsługują mieszkańców osiedli przygranicznych (wpływ na wynik: 30,34% zamiast 30,33%).

Mapy
Pokrycie osiedli strefą 300 m

Pokrycie osiedli

Zagęszczenie paczkomatów

Zagęszczenie paczkomatów

Obszary bez paczkomatu w zasięgu 300 m

Obszary poza zasięgiem

Wyniki
Strefa 300 m obejmuje 30,3% powierzchni Wrocławia (292,5 km²).
Bieńkowice to jedyne osiedle bez żadnego paczkomatu w zasięgu 300 m (0%).
Pokrycie poniżej 10% mają też: Świniary (3,1%), Osobowice - Rędzin (5,7%), Zacisze - Zalesie - Szczytniki (8,2%), Jerzmanowo - Jarnołtów - Strachowice - Osiniec (8,5%).
Najlepiej obsłużone są osiedla centralne: Powstańców Śląskich (96,1%), Huby (91,5%), Przedmieście Świdnickie (90,7%), Nadodrze (86,7%).
Największe zagęszczenie: Huby (9,7 paczkomatu/km²), Plac Grunwaldzki (9,0/km²), Powstańców Śląskich (8,4/km²).
Pokrycie	Liczba osiedli
bardzo słabe (< 25%)	12
słabe (25–50%)	20
średnie (50–75%)	8
dobre (> 75%)	8
Pełna tabela: statystyki_osiedla.csv.

Ograniczenia
Bufor liczony jest w linii prostej. Rzeczywista droga piesza (ulice, rzeki, tory) jest dłuższa, więc faktyczny zasięg jest mniejszy. Dokładniejszym podejściem byłyby izochrony po sieci drogowej (np. wtyczka ORS Tools / QNEAT3).
Odsetek liczony jest od całej powierzchni osiedla, także lasów, pól i terenów niezabudowanych. Dlatego osiedla peryferyjne (Leśnica, Osobowice, Świniary) wypadają gorzej, niż wynikałoby to z liczby mieszkańców bez dostępu.
Wyniki zależą od kompletności danych pobranych z API InPost.
