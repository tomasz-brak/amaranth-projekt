from amaranth.sim import Simulator, Period, SimulatorContext

from hello_amaranth.alu import ALU
from hello_amaranth.isa import Operation 

dut = ALU()
async def bench(ctx: SimulatorContext):
    ctx.set(dut.opSelect, Operation.ADD)
    ctx.set(dut.a, 10)
    ctx.set(dut.b, 5)
    ctx.set(dut.ldf, 1)

    await ctx.tick().repeat(1)
    ctx.set(dut.ldf, 0)
    await ctx.tick().repeat(1)

    ctx.set(dut.a, 10)
    ctx.set(dut.b, 11)
    await ctx.tick().repeat(1)

    ctx.set(dut.ldf, 1)

    await ctx.tick().repeat(1)

    ctx.set(dut.opSelect, Operation.NOR)
    ctx.set(dut.a, 0)
    ctx.set(dut.b, 0)
    ctx.set(dut.ldf, 1)
    await ctx.tick().repeat(1)

    # Test MIN (-5 oraz 10 -> wynik ma być -5)
    ctx.set(dut.opSelect, Operation.MIN)
    ctx.set(dut.a, -5)
    ctx.set(dut.b, 10)
    ctx.set(dut.ldf, 1)
    await ctx.tick().repeat(1)

    # Test MAX (-5 oraz 10 -> wynik ma być 10)
    ctx.set(dut.opSelect, Operation.MAX)
    await ctx.tick().repeat(1)

    # Test ABS (z -12 -> wynik ma być 12)
    ctx.set(dut.opSelect, Operation.ABS)
    ctx.set(dut.a, -12)
    await ctx.tick().repeat(1)

if __name__ == "__main__":
    sim = Simulator(dut)
    sim.add_clock(Period(MHz=1))
    sim.add_testbench(bench)
    with sim.write_vcd("alu.vcd"):
        sim.run()
