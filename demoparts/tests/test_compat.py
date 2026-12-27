from dataclasses import replace

from django.test import SimpleTestCase

from demoparts.compat import Part, check_build

CPU_0101 = Part(
    'processor', 'Intel Core i5-12400F processor',
    data={'socket': 'LGA1700', 'power_w': 117})
CPU_0102 = Part(
    'processor', 'AMD Ryzen 9 7900X', data={'socket': 'AM5', 'power_w': 170})
CPU_0103 = Part('processor', 'AMD Ryzen 5 7600', data={'socket': 'AM5'})
MB_0201 = Part(
    'motherboard', 'ASUS PRIME B760M-A AX',
    data={'socket': 'LGA1700', 'memory_type': 'DDR5'})
MB_0202 = Part(
    'motherboard', 'ASUS PRIME B650M-A AX II',
    data={'socket': 'AM5', 'memory_type': 'DDR5'})
MB_0203 = Part(
    'motherboard', 'ASUS PRIME B760M-A D4-CSM',
    data={'socket': 'LGA1700', 'memory_type': 'DDR4'})
RAM_0301 = Part(
    'memory', 'Corsair VENGEANCE 16GB (2x8GB) DDR5 6000MT/s CL36',
    data={'memory_type': 'DDR5'})
RAM_0302 = Part(
    'memory', 'Corsair VENGEANCE LPX 16GB (2 x 8GB) DDR4 3200MHz C16',
    data={'memory_type': 'DDR4'})
GPU_0401 = Part(
    'graphics-card', 'ASUS TUF Gaming GeForce RTX 5080 16GB GDDR7 OC Edition',
    data={'length_mm': 348, 'power_w': 360})
GPU_0402 = Part(
    'graphics-card', "Intel Arc B580 graphics (Intel's own card)",
    data={'length_mm': 272, 'power_w': 190})
PSU_0601 = Part('power-supply', 'Corsair CX Series CX650', data={'power_w': 650})
CASE_0501 = Part('case', 'ASUS Prime AP201 MicroATX Case', data={'max_gpu_length_mm': 338})
CASE_0502 = Part('case', 'NZXT H3 Flow', data={'max_gpu_length_mm': 377})


class ProcessorFitsMotherboardTests(SimpleTestCase):
    def test_r01_processor_fits_motherboard(self):
        self.assertEqual(check_build([CPU_0101, MB_0201]), [])

    def test_r01_processor_must_fit_motherboard(self):
        [problem] = check_build([CPU_0101, MB_0202])
        self.assertEqual(problem.rule, 'R-01')
        self.assertEqual(
            problem.text,
            'The processor does not fit the motherboard: Intel Core i5-12400F '
            'processor needs socket LGA1700, ASUS PRIME B650M-A AX II has socket AM5.')
        self.assertEqual(problem.parts, (CPU_0101, MB_0202))
        self.assertTrue(problem.stops_order)

    def test_r01_unknown_socket_is_not_an_error(self):
        for data in ({}, {'socket': None}):
            with self.subTest(data=data):
                unknown = Part('motherboard', 'Unknown board', data=data)
                self.assertEqual(check_build([CPU_0101, unknown]), [])
                # The other motherboard is still checked.
                self.assertEqual(len(check_build([CPU_0101, unknown, MB_0202])), 1)


class MemoryFitsMotherboardTests(SimpleTestCase):
    def test_r02_memory_fits_motherboard(self):
        self.assertEqual(check_build([RAM_0301, MB_0201]), [])

    def test_r02_memory_must_fit_motherboard(self):
        [problem] = check_build([RAM_0302, MB_0201])
        self.assertEqual(problem.rule, 'R-02')
        self.assertEqual(
            problem.text,
            'The memory does not fit the motherboard: Corsair VENGEANCE LPX 16GB '
            '(2 x 8GB) DDR4 3200MHz C16 is DDR4, ASUS PRIME B760M-A AX takes DDR5.')
        self.assertEqual(problem.parts, (RAM_0302, MB_0201))
        self.assertTrue(problem.stops_order)

    def test_r02_unknown_memory_type_is_not_an_error(self):
        for data in ({}, {'memory_type': None}):
            with self.subTest(data=data):
                unknown_board = Part('motherboard', 'Unknown board', data=data)
                unknown_memory = Part('memory', 'Unknown memory', data=data)
                self.assertEqual(check_build([RAM_0302, unknown_board]), [])
                self.assertEqual(check_build([unknown_memory, MB_0201]), [])
                # The other parts are still checked.
                self.assertEqual(
                    len(check_build([RAM_0302, unknown_memory, unknown_board, MB_0201])), 1)


class GraphicsCardFitsCaseTests(SimpleTestCase):
    def test_r03_graphics_card_fits_case(self):
        self.assertEqual(check_build([GPU_0402, CASE_0502]), [])

    def test_r03_graphics_card_must_fit_case(self):
        [problem] = check_build([GPU_0401, CASE_0501])
        self.assertEqual(problem.rule, 'R-03')
        self.assertEqual(
            problem.text,
            'The graphics card does not fit the case: ASUS TUF Gaming GeForce RTX 5080 '
            '16GB GDDR7 OC Edition is 348 mm long, ASUS Prime AP201 MicroATX Case takes '
            'up to 338 mm.')
        self.assertEqual(problem.parts, (GPU_0401, CASE_0501))
        self.assertTrue(problem.stops_order)

    def test_r03_same_length_fits_and_one_mm_more_does_not(self):
        same = Part('graphics-card', GPU_0401.name, data={'length_mm': 338})
        longer = Part('graphics-card', GPU_0401.name, data={'length_mm': 339})
        self.assertEqual(check_build([same, CASE_0501]), [])
        [problem] = check_build([longer, CASE_0501])
        self.assertIn('is 339 mm long', problem.text)

    def test_r03_unknown_length_is_not_an_error(self):
        for data in ({}, {'length_mm': None, 'max_gpu_length_mm': None}):
            with self.subTest(data=data):
                unknown_card = Part('graphics-card', 'Unknown card', data=data)
                unknown_case = Part('case', 'Unknown case', data=data)
                self.assertEqual(check_build([GPU_0401, unknown_case]), [])
                self.assertEqual(check_build([unknown_card, CASE_0501]), [])
                # The other parts are still checked.
                self.assertEqual(
                    len(check_build([GPU_0401, unknown_card, unknown_case, CASE_0501])), 1)


class PowerSupplyIsStrongEnoughTests(SimpleTestCase):
    def test_r04_power_supply_is_strong_enough(self):
        self.assertEqual(check_build([CPU_0101, GPU_0402, PSU_0601]), [])

    def test_r04_power_supply_is_too_weak(self):
        [problem] = check_build([CPU_0102, GPU_0401, PSU_0601])
        self.assertEqual(problem.rule, 'R-04')
        self.assertEqual(
            problem.text,
            'The power supply is too weak: AMD Ryzen 9 7900X (170 W) and ASUS TUF '
            'Gaming GeForce RTX 5080 16GB GDDR7 OC Edition (360 W) need 530 W '
            'together, 689 W with the 30% reserve. Corsair CX Series CX650 gives 650 W.')
        self.assertEqual(problem.parts, (CPU_0102, GPU_0401, PSU_0601))
        self.assertTrue(problem.stops_order)

    def test_r04_exactly_the_reserve_is_enough(self):
        at_limit = replace(GPU_0401, data={'power_w': 330})
        self.assertEqual(check_build([CPU_0102, at_limit, PSU_0601]), [])
        over_limit = replace(GPU_0401, data={'power_w': 331})
        [problem] = check_build([CPU_0102, over_limit, PSU_0601])
        self.assertIn('(331 W) need 501 W together, 652 W with', problem.text)

    def test_r04_needs_all_three_parts(self):
        weak = [CPU_0102, GPU_0401, PSU_0601]
        for missing in weak:
            with self.subTest(missing=missing.kind):
                self.assertEqual(
                    check_build([part for part in weak if part != missing]), [])

    def test_r04_unknown_power_is_not_an_error(self):
        weak = [CPU_0102, GPU_0401, PSU_0601]
        for part in weak:
            for data in ({}, {'power_w': None}):
                with self.subTest(kind=part.kind, data=data):
                    unknown = Part(part.kind, 'Unknown part', data=data)
                    others = [other for other in weak if other != part]
                    self.assertEqual(check_build([unknown, *others]), [])
                    # The other parts are still checked.
                    self.assertEqual(len(check_build([unknown, *weak])), 1)

    def test_r04_power_of_two_graphics_cards_is_not_added_up(self):
        # 170 + 190 W is fine. With both cards added up it would not be.
        second = replace(GPU_0402, name='Second card')
        self.assertEqual(check_build([CPU_0102, GPU_0402, second, PSU_0601]), [])
        # Only the card that needs too much is named.
        [problem] = check_build([CPU_0102, GPU_0402, GPU_0401, PSU_0601])
        self.assertEqual(problem.parts, (CPU_0102, GPU_0401, PSU_0601))


class SeveralProblemsTests(SimpleTestCase):
    def test_r09_processor_and_memory_problems_come_together(self):
        problems = check_build([CPU_0103, MB_0203, RAM_0301])
        self.assertEqual([problem.rule for problem in problems], ['R-01', 'R-02'])
