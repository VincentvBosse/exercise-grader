import os
import _hopper_harness as harness
SUBMISSION = os.environ["SUBMISSION"]

def test_ex1c_converter_sheet_example():
    sim_input = "r\n2.0\nA\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'r = 2.0 entspricht A = 12.57']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"

def test_ex1c_converter_r_to_U():
    sim_input = "r\n6.5\nU\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'r = 6.5 entspricht U = 40.84']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"

def test_ex1c_converter_U_to_r():
    sim_input = "U\n2.0\nr\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'U = 2.0 entspricht r = 0.32']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"

def test_ex1c_converter_U_to_A():
    sim_input = "U\n15.0\nA\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'U = 15.0 entspricht A = 17.9']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"

def test_ex1c_converter_A_to_r():
    sim_input = "A\n4.0\nr\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'A = 4.0 entspricht r = 1.13']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"

def test_ex1c_converter_A_to_U():
    sim_input = "A\n5.0\nU\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'A = 5.0 entspricht U = 7.93']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"

def test_ex1c_converter_source_target_same():
    sim_input = "A\n2.0\nA\n"
    ex_out = ['Gegeben [r / U / A]: Wert: Gesucht [r / U / A]: ', 'A = 2.0 entspricht A = 2.0']
    proc = harness.run_program(os.path.join(SUBMISSION, "converter.py"), stdin_text=sim_input)
    captured = proc.lines
    assert captured == ex_out, f"output: {captured} did not match expected output: {ex_out}"