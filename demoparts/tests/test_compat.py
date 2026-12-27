from django.test import SimpleTestCase

from demoparts.compat import Part, check_build

CPU_0101 = Part('processor', 'Intel Core i5-12400F processor', data={'socket': 'LGA1700'})
MB_0201 = Part('motherboard', 'ASUS PRIME B760M-A AX', data={'socket': 'LGA1700'})
MB_0202 = Part('motherboard', 'ASUS PRIME B650M-A AX II', data={'socket': 'AM5'})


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
