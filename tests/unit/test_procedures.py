from capstone.memory.procedures import load_electronics_return_procedure


def test_m3_c4_loads_current_electronics_return_procedure(tmp_path):
    policy_file = tmp_path / "category-electronics.md"
    policy = (
        "### 4.2.1 Return Window\nCheck the delivery date.\n\n"
        "### 4.2.2 Packaging\nCheck the original packaging.\n\n"
        "### 4.2.3 Fees\nThe pickup fee is 99 rupees.\n"
    )
    policy_file.write_text(policy, encoding="utf-8")

    original = load_electronics_return_procedure(tmp_path)

    assert [chunk.section for chunk in original] == [
        "4.2.1 Return Window",
        "4.2.2 Packaging",
        "4.2.3 Fees",
    ]
    assert "99 rupees" in original[2].text

    policy_file.write_text(policy.replace("99 rupees", "120 rupees"), encoding="utf-8")
    updated = load_electronics_return_procedure(tmp_path)

    assert "120 rupees" in updated[2].text