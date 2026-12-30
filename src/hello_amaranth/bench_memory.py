from amaranth.sim import Simulator, Period, SimulatorContext

from hello_amaranth.memory import MemorySubsystem

# Przykładowy "program" załadowany od adresu 0
initial_program = [0xABCD, 0x0012, 0x0034]
dut = MemorySubsystem(depth=256, data_width=16, init_data=initial_program)


async def bench(ctx: SimulatorContext):
    print("=== START TESTÓW UKŁADU WSPÓŁPRACY Z PAMIĘCIĄ ===")

    # 1. Odczyt z adresu 0 (wstępnie załadowany program)
    ctx.set(dut.iface.a, 0)
    ctx.set(dut.iface.s_mar, 1)
    ctx.set(dut.iface.m_nio, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.s_mar, 0)
    ctx.set(dut.iface.rd, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.rd, 0)
    val = ctx.get(dut.iface.di)
    print(f"[1] Odczyt programu [addr=0]:   {hex(val)} (oczekiwano 0xabcd)")

    # 2. Zapis i odczyt wartości 0x1234 pod adresem 5
    ctx.set(dut.iface.a, 5)
    ctx.set(dut.iface.do, 0x1234)
    ctx.set(dut.iface.s_mar, 1)
    ctx.set(dut.iface.s_mbr, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.s_mar, 0)
    ctx.set(dut.iface.s_mbr, 0)
    ctx.set(dut.iface.wr, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.wr, 0)

    # Wyczyszczenie MBR i ponowny odczyt z adresu 5
    ctx.set(dut.iface.do, 0)
    ctx.set(dut.iface.s_mbr, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.s_mbr, 0)
    ctx.set(dut.iface.rd, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.rd, 0)
    val = ctx.get(dut.iface.di)
    print(f"[2] Zapis/Odczyt [addr=5]:      {hex(val)} (oczekiwano 0x1234)")

    # 3. Przypadek graniczny: ostatni adres (255) i maksymalna wartość (0xFFFF)
    ctx.set(dut.iface.a, 255)
    ctx.set(dut.iface.do, 0xFFFF)
    ctx.set(dut.iface.s_mar, 1)
    ctx.set(dut.iface.s_mbr, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.s_mar, 0)
    ctx.set(dut.iface.s_mbr, 0)
    ctx.set(dut.iface.wr, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.wr, 0)

    ctx.set(dut.iface.rd, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.rd, 0)
    val = ctx.get(dut.iface.di)
    print(f"[3] Graniczny [addr=255]:       {hex(val)} (oczekiwano 0xffff)")

    # 4. Ochrona I/O (M/~IO = 0 nie może nadpisać komórki 5)
    ctx.set(dut.iface.a, 5)
    ctx.set(dut.iface.do, 0x9999)
    ctx.set(dut.iface.s_mar, 1)
    ctx.set(dut.iface.s_mbr, 1)
    ctx.set(dut.iface.m_nio, 0)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.s_mar, 0)
    ctx.set(dut.iface.s_mbr, 0)
    ctx.set(dut.iface.wr, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.wr, 0)

    # Powrót na M/~IO = 1 i sprawdzenie, czy adres 5 nadal ma 0x1234
    ctx.set(dut.iface.m_nio, 1)
    ctx.set(dut.iface.rd, 1)
    await ctx.tick().repeat(1)
    ctx.set(dut.iface.rd, 0)
    val = ctx.get(dut.iface.di)
    print(f"[4] Ochrona I/O [addr=5]:       {hex(val)} (oczekiwano nadal 0x1234)")


if __name__ == "__main__":
    sim = Simulator(dut)
    sim.add_clock(Period(MHz=1))
    sim.add_testbench(bench)
    with sim.write_vcd("memory.vcd"):
        sim.run()