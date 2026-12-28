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
    data={'socket': 'LGA1700', 'memory_type': 'DDR5', 'form_factor': 'micro-ATX'})
MB_0202 = Part(
    'motherboard', 'ASUS PRIME B650M-A AX II',
    data={'socket': 'AM5', 'memory_type': 'DDR5', 'form_factor': 'micro-ATX'})
MB_0203 = Part(
    'motherboard', 'ASUS PRIME B760M-A D4-CSM',
    data={'socket': 'LGA1700', 'memory_type': 'DDR4', 'form_factor': 'micro-ATX'})
MB_0204 = Part(
    'motherboard', 'ASUS PRIME B850-PLUS WIFI',
    data={'socket': 'AM5', 'memory_type': 'DDR5', 'form_factor': 'ATX'})
MB_0206 = Part(
    'motherboard', 'ASUS ROG STRIX B850-I GAMING WIFI',
    data={'socket': 'AM5', 'memory_type': 'DDR5', 'form_factor': 'mini-ITX'})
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
CASE_0501 = Part(
    'case', 'ASUS Prime AP201 MicroATX Case',
    data={'max_gpu_length_mm': 338, 'fits_boards': 'mini-ITX; micro-ATX'})
CASE_0502 = Part(
    'case', 'NZXT H3 Flow',
    data={'max_gpu_length_mm': 377, 'fits_boards': 'mini-ITX; micro-ATX'})
CASE_0503 = Part(
    'case', 'NZXT H5 Flow',
    data={'max_gpu_length_mm': 410, 'fits_boards': 'mini-ITX; micro-ATX; ATX; E-ATX up to 277 mm'})
CASE_0505 = Part(
    'case', 'NZXT H2 Flow',
    data={'max_gpu_length_mm': 331, 'fits_boards': 'mini-ITX'})


def rules(parts):
    return [problem.rule for problem in check_build(parts)]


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
                self.assertEqual(rules([CPU_0101, unknown]), ['R-05'])
                # The other motherboard is still checked.
                self.assertEqual(rules([CPU_0101, unknown, MB_0202]),
                    ['R-12', 'R-01', 'R-05'])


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
                self.assertEqual(rules([RAM_0302, unknown_board]), ['R-05'])
                self.assertEqual(rules([unknown_memory, MB_0201]), ['R-05'])
                # The other parts are still checked.
                self.assertEqual(
                    rules([RAM_0302, unknown_memory, unknown_board, MB_0201]),
                    ['R-12', 'R-12', 'R-02', 'R-05', 'R-05'])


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
                self.assertEqual(rules([GPU_0401, unknown_case]), ['R-05'])
                self.assertEqual(rules([unknown_card, CASE_0501]), ['R-05'])
                # The other parts are still checked.
                self.assertEqual(
                    rules([GPU_0401, unknown_card, unknown_case, CASE_0501]),
                    ['R-12', 'R-12', 'R-03', 'R-05', 'R-05'])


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
                    self.assertEqual(rules([unknown, *others]), ['R-05'])
                    # The other parts are still checked.
                    self.assertEqual(
                        rules([unknown, *weak]), ['R-12', 'R-04', 'R-05'])

    def test_r04_power_of_two_graphics_cards_is_not_added_up(self):
        # 170 + 190 W is fine. With both cards added up it would not be.
        second = replace(GPU_0402, name='Second card')
        self.assertEqual(rules([CPU_0102, GPU_0402, second, PSU_0601]), ['R-12'])
        # Only the card that needs too much is named.
        [two_cards, problem] = check_build([CPU_0102, GPU_0402, GPU_0401, PSU_0601])
        self.assertEqual(two_cards.rule, 'R-12')
        self.assertEqual(problem.rule, 'R-04')
        self.assertEqual(problem.parts, (CPU_0102, GPU_0401, PSU_0601))


class MotherboardFitsCaseTests(SimpleTestCase):
    def test_r27_motherboard_fits_case(self):
        self.assertEqual(check_build([MB_0201, CASE_0502]), [])
        self.assertEqual(check_build([MB_0204, CASE_0503]), [])

    def test_r27_motherboard_must_fit_case(self):
        [problem] = check_build([MB_0204, CASE_0501])
        self.assertEqual(problem.rule, 'R-27')
        self.assertEqual(
            problem.text,
            'The motherboard does not fit the case: ASUS PRIME B850-PLUS WIFI is ATX, '
            'ASUS Prime AP201 MicroATX Case takes mini-ITX and micro-ATX.')
        self.assertEqual(problem.parts, (MB_0204, CASE_0501))
        self.assertTrue(problem.stops_order)

    def test_r27_smallest_case_takes_only_the_smallest_size(self):
        self.assertEqual(check_build([MB_0206, CASE_0505]), [])
        [problem] = check_build([MB_0201, CASE_0505])
        self.assertEqual(
            problem.text,
            'The motherboard does not fit the case: ASUS PRIME B760M-A AX is '
            'micro-ATX, NZXT H2 Flow takes mini-ITX.')

    def test_r27_names_all_the_sizes_in_our_order(self):
        case = replace(CASE_0503, data={'fits_boards': 'micro-ATX; mini-ITX; ATX'})
        [problem] = check_build([replace(MB_0204, data={'form_factor': 'XL-ATX'}), case])
        self.assertIn(
            'is XL-ATX, NZXT H5 Flow takes micro-ATX, mini-ITX and ATX.', problem.text)

    def test_r27_unknown_size_is_not_an_error(self):
        for data in ({}, {'form_factor': None, 'fits_boards': None}):
            with self.subTest(data=data):
                unknown_board = Part('motherboard', 'Unknown board', data=data)
                unknown_case = Part('case', 'Unknown case', data=data)
                self.assertEqual(rules([MB_0204, unknown_case]), ['R-05'])
                self.assertEqual(rules([unknown_board, CASE_0501]), ['R-05'])
                # The other parts are still checked.
                self.assertEqual(
                    rules([MB_0204, unknown_board, unknown_case, CASE_0501]),
                    ['R-12', 'R-12', 'R-27', 'R-05', 'R-05'])


class MissingDataTests(SimpleTestCase):
    def test_r05_missing_case_limit(self):
        unknown = replace(CASE_0503, data={})
        [problem] = check_build([GPU_0401, unknown])
        self.assertEqual(problem.rule, 'R-05')
        self.assertEqual(
            problem.text,
            'We cannot check this: we do not know the maximum graphics card length '
            'of NZXT H5 Flow.')
        self.assertEqual(problem.parts, (unknown,))
        self.assertFalse(problem.stops_order)

    def test_r05_names_every_value(self):
        good_build = [CPU_0101, MB_0201, RAM_0301, GPU_0402, CASE_0502, PSU_0601]
        self.assertEqual(check_build(good_build), [])
        for part, code, words in (
                (CPU_0101, 'socket', 'socket'),
                (CPU_0101, 'power_w', 'power draw'),
                (MB_0201, 'socket', 'socket'),
                (MB_0201, 'memory_type', 'memory type'),
                (MB_0201, 'form_factor', 'size'),
                (RAM_0301, 'memory_type', 'memory type'),
                (GPU_0402, 'length_mm', 'length'),
                (GPU_0402, 'power_w', 'power draw'),
                (CASE_0502, 'max_gpu_length_mm', 'maximum graphics card length'),
                (CASE_0502, 'fits_boards', 'motherboard sizes'),
                (PSU_0601, 'power_w', 'power output')):
            absent = {key: value for key, value in part.data.items() if key != code}
            for data in (absent, {**part.data, code: None}):
                with self.subTest(kind=part.kind, data=data):
                    unknown = replace(part, data=data)
                    [problem] = check_build(
                        [unknown if other == part else other for other in good_build])
                    self.assertEqual(
                        problem.text,
                        f'We cannot check this: we do not know the {words} of {part.name}.')
                    self.assertEqual(problem.parts, (unknown,))
                    self.assertFalse(problem.stops_order)

    def test_r05_says_nothing_until_all_parts_are_there(self):
        # Nothing is known about any of these parts.
        processor, board, memory, card, case, supply = (
            Part(kind, f'Unknown {kind}') for kind in (
                'processor', 'motherboard', 'memory', 'graphics-card', 'case',
                'power-supply'))
        for parts in (
                [processor], [board], [memory], [card], [case], [supply],
                [processor, memory], [processor, card], [processor, supply],
                [card, supply], [memory, case]):
            with self.subTest(kinds=[part.kind for part in parts]):
                self.assertEqual(check_build(parts), [])
        self.assertEqual(rules([processor, board]), ['R-05'] * 2)
        self.assertEqual(rules([processor, card, supply]), ['R-05'] * 3)
        self.assertEqual(rules([board, case]), ['R-05'] * 2)

    def test_r05_each_missing_value_is_named_once(self):
        unknown = replace(CPU_0103, data={'power_w': 65})
        [two_boards, problem] = check_build([unknown, MB_0201, MB_0202])
        self.assertEqual(two_boards.rule, 'R-12')
        self.assertEqual(problem.rule, 'R-05')
        self.assertEqual(problem.parts, (unknown,))
        # Two missing values of one part are two texts.
        nothing_known = replace(MB_0201, data={})
        texts = [
            problem.text
            for problem in check_build([CPU_0101, nothing_known, RAM_0301])]
        self.assertEqual(texts, [
            'We cannot check this: we do not know the socket of ASUS PRIME B760M-A AX.',
            'We cannot check this: we do not know the memory type of ASUS PRIME '
            'B760M-A AX.'])

    def test_r05_other_checks_still_run(self):
        unknown = replace(CASE_0503, data={})
        problems = check_build([GPU_0401, unknown, CPU_0101, MB_0202])
        self.assertEqual(
            [(problem.rule, problem.stops_order) for problem in problems],
            [('R-01', True), ('R-05', False), ('R-05', False)])


class OneOfEachKindTests(SimpleTestCase):
    def test_r12_two_of_the_same_part(self):
        for part, words in (
                (CPU_0101, '2 processors'),
                (MB_0201, '2 motherboards'),
                (RAM_0301, '2 memory kits'),
                (GPU_0402, '2 graphics cards'),
                (CASE_0502, '2 cases'),
                (PSU_0601, '2 power supplies')):
            with self.subTest(kind=part.kind):
                two = replace(part, quantity=2)
                [problem] = check_build([two])
                self.assertEqual(problem.rule, 'R-12')
                self.assertEqual(
                    problem.text,
                    f'One cart is one PC, and you have {words}. Please keep one and '
                    'order the rest separately.')
                self.assertEqual(problem.parts, (two,))
                self.assertTrue(problem.stops_order)

    def test_r12_two_different_parts_of_a_kind(self):
        [problem] = check_build([MB_0201, MB_0202])
        self.assertEqual(problem.rule, 'R-12')
        self.assertIn('you have 2 motherboards.', problem.text)
        self.assertEqual(problem.parts, (MB_0201, MB_0202))

    def test_r12_quantities_are_added_up(self):
        [problem] = check_build([replace(MB_0201, quantity=2), MB_0202])
        self.assertIn('you have 3 motherboards.', problem.text)

    def test_r12_every_motherboard_is_checked_for_fit(self):
        other_board = replace(MB_0201, name='ASUS TUF GAMING B760-PLUS WIFI')
        problems = check_build([CPU_0103, MB_0201, other_board])
        self.assertEqual(
            [(problem.rule, problem.parts) for problem in problems],
            [('R-12', (MB_0201, other_board)),
             ('R-01', (CPU_0103, MB_0201)),
             ('R-01', (CPU_0103, other_board))])
        self.assertEqual(
            rules([CPU_0103, replace(MB_0201, quantity=2)]), ['R-12', 'R-01'])


class SeveralProblemsTests(SimpleTestCase):
    def test_r09_processor_and_memory_problems_come_together(self):
        problems = check_build([CPU_0103, MB_0203, RAM_0301])
        self.assertEqual([problem.rule for problem in problems], ['R-01', 'R-02'])


class OtherKindTests(SimpleTestCase):
    # Its values would fail every check if it were one of the six kinds.
    CABLE = Part(
        'cable', 'SATA cable', quantity=2,
        data={'socket': 'SATA', 'memory_type': 'SATA', 'length_mm': 9999,
              'max_gpu_length_mm': 1, 'power_w': 9999, 'form_factor': 'SATA',
              'fits_boards': 'SATA'})

    def test_r18_other_kind_is_ignored(self):
        good_build = [CPU_0101, MB_0201, RAM_0301, GPU_0402, CASE_0502, PSU_0601]
        self.assertEqual(check_build([*good_build, self.CABLE]), [])
        # Nothing is known about it: no R-05 text either.
        self.assertEqual(
            check_build([*good_build, replace(self.CABLE, data={})]), [])

    def test_r18_six_kinds_next_to_other_kind_are_checked(self):
        [problem] = check_build([self.CABLE, CPU_0101, MB_0202])
        self.assertEqual(problem.rule, 'R-01')
        self.assertEqual(problem.parts, (CPU_0101, MB_0202))


class ReasonTests(SimpleTestCase):
    def test_r00_every_problem_has_a_reason(self):
        unknown = replace(CASE_0503, data={})
        for parts, rule, reason in (
                ([CPU_0101, MB_0202], 'R-01', 'processor LGA1700 != motherboard AM5'),
                ([RAM_0302, MB_0201], 'R-02', 'memory DDR4 != motherboard DDR5'),
                ([GPU_0401, CASE_0501], 'R-03', 'card 348 mm > case 338 mm'),
                ([CPU_0102, GPU_0401, PSU_0601], 'R-04',
                 'power supply 650 W < 689 W (170 W + 360 W, with the 30% reserve)'),
                ([GPU_0401, unknown], 'R-05',
                 'maximum graphics card length is not known'),
                ([MB_0201, MB_0202], 'R-12', '2 motherboards > 1'),
                ([MB_0204, CASE_0501], 'R-27',
                 'motherboard ATX not in case mini-ITX; micro-ATX')):
            with self.subTest(rule=rule):
                [problem] = check_build(parts)
                self.assertEqual((problem.rule, problem.reason), (rule, reason))
