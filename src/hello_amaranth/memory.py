from amaranth import *  # pyright: ignore[reportWildcardImportFromLibrary]
from amaranth.lib import memory


class MemoryInterface(Elaboratable):
    """
    Układ współpracy z pamięcią (odpowiednik modułu busint z Załącznika 1 i 2).
    Zawiera zatrzaski/rejestry MAR (32-bit) i MBR (16-bit) poza plikiem rejestrów.
    """
    def __init__(self) -> None:
        # Wejścia od procesora (rejestrów i ALU)
        self.a = Signal(32)          # Adres A (z PC, SP, AD lub ATMP)
        self.do = Signal(16)         # Dane DO z ALU do zapisu
        self.s_mar = Signal()        # 1 = zapis A do MAR, 0 = pamiętanie
        self.s_mbr = Signal()        # 1 = zapis DO do MBR, 0 = pamiętanie
        self.wr = Signal()           # 1 = zapis na magistralę D (D = MBR)
        self.rd = Signal()           # 1 = odczyt z magistrali D (MBR = D)
        self.m_nio = Signal(init=1)  # 1 = pamięć (M), 0 = wejście/wyjście (IO)

        # Wyjście do procesora (na magistrale wewnętrzne rejestrów)
        self.di = Signal(16)         # Dane DI przekazywane z MBR

        # Magistrale zewnętrzne (do podłączenia pamięci RAM lub urządzeń I/O)
        self.ad_bus = Signal(32)     # AD[31:0]
        self.d_in = Signal(16)       # D[15:0] odczyt z pamięci/IO
        self.d_out = Signal(16)      # D[15:0] zapis do pamięci/IO
        self.wr_bus = Signal()
        self.rd_bus = Signal()
        self.m_nio_bus = Signal()

        # Rejestry wewnętrzne (widoczne w symulacji / Surferze)
        self.mar = Signal(32)
        self.mbr = Signal(16)

    def elaborate(self, platform):
        m = Module()

        # Rejestr MAR (Memory Address Register)
        with m.If(self.s_mar):
            m.d.sync += self.mar.eq(self.a)

        # Rejestr MBR (Memory Buffer Register)
        # Priorytet: zapis z ALU (S_MBR = 1) albo odczyt z magistrali danych (RD = 1)
        with m.If(self.s_mbr):
            m.d.sync += self.mbr.eq(self.do)
        with m.Elif(self.rd):
            m.d.sync += self.mbr.eq(self.d_in)

        # Połączenie rejestrów i sygnałów sterujących z magistralami
        m.d.comb += [
            self.ad_bus.eq(self.mar),
            self.di.eq(self.mbr),
            self.wr_bus.eq(self.wr),
            self.rd_bus.eq(self.rd),
            self.m_nio_bus.eq(self.m_nio),
        ]

        # Wystawienie danych na magistralę wyjściową tylko podczas zapisu (WR = 1)
        with m.If(self.wr):
            m.d.comb += self.d_out.eq(self.mbr)
        with m.Else():
            m.d.comb += self.d_out.eq(0)

        return m


class MemoryUnit(Elaboratable):
    """
    Pamięć RAM (domyślnie 256 słów po 16 bitów).
    Pozwala załadować przykładowy program przez parametr init_data.
    """
    def __init__(self, depth: int = 256, data_width: int = 16, init_data: list[int] | None = None) -> None:
        self.depth = depth
        self.data_width = data_width
        self.addr = Signal(range(depth))
        self.data_in = Signal(data_width)
        self.data_out = Signal(data_width)
        self.write_enable = Signal()

        # Przygotowanie zawartości początkowej pamięci (reszta uzupełniana zerami)
        if init_data is None:
            self.init = [0] * depth
        else:
            self.init = (init_data + [0] * depth)[:depth]

    def elaborate(self, platform):
        m = Module()
        m.submodules.ram = ram = memory.Memory(
            shape=unsigned(self.data_width),
            depth=self.depth,
            init=self.init,
        )

        # Port odczytu (kombinacyjny)
        rd_port = ram.read_port(domain="comb")
        m.d.comb += [
            rd_port.addr.eq(self.addr),
            self.data_out.eq(rd_port.data),
        ]

        # Port zapisu (synchroniczny)
        wr_port = ram.write_port()
        m.d.comb += [
            wr_port.addr.eq(self.addr),
            wr_port.data.eq(self.data_in),
            wr_port.en.eq(self.write_enable),
        ]
        return m


class MemorySubsystem(Elaboratable):
    """
    Kompletny podsystem pamięci: łączy MemoryInterface (busint) z pamięcią RAM.
    Gotowy do bezpośredniego podłączenia do jednostki sterującej i rejestrów.
    """
    def __init__(self, depth: int = 256, data_width: int = 16, init_data: list[int] | None = None) -> None:
        self.iface = MemoryInterface()
        self.ram = MemoryUnit(depth=depth, data_width=data_width, init_data=init_data)

    def elaborate(self, platform):
        m = Module()
        m.submodules.iface = self.iface
        m.submodules.ram = self.ram

        m.d.comb += [
            self.ram.addr.eq(self.iface.ad_bus[: len(self.ram.addr)]),
            self.ram.data_in.eq(self.iface.d_out),
            self.iface.d_in.eq(self.ram.data_out),
            # Zapis do pamięci RAM tylko gdy WR = 1 i wybrana jest pamięć (M/~IO = 1)
            self.ram.write_enable.eq(self.iface.wr_bus & self.iface.m_nio_bus),
        ]
        return m