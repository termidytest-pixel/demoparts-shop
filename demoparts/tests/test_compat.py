from django.test import SimpleTestCase

from demoparts.compat import Part, check_build

CPU_0101 = Part('processor', 'Intel Core i5-12400F processor', data={'socket': 'LGA1700'})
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


class SeveralProblemsTests(SimpleTestCase):
    def test_r09_processor_and_memory_problems_come_together(self):
        problems = check_build([CPU_0103, MB_0203, RAM_0301])
        self.assertEqual([problem.rule for problem in problems], ['R-01', 'R-02'])
