import unittest

from port_export.render import render_csv

# The worked example the owner confirmed at Gate 2 (spec.md, User Story 1).
EXAMPLE_PORTS = [
    {"port": 1, "label": "core-sw1 uplink", "baud": 9600, "connected": True},
    {"port": 2, "label": 'Rack 4, "spare"', "baud": 115200, "connected": False},
    {"port": 3, "label": "", "baud": 9600, "connected": True},
]
EXAMPLE_BYTES = (
    b"port,label,baud,connected\r\n"
    b"1,core-sw1 uplink,9600,true\r\n"
    b'2,"Rack 4, ""spare""",115200,false\r\n'
    b"3,,9600,true\r\n"
)


class RenderTests(unittest.TestCase):
    def test_worked_example_is_byte_for_byte(self):
        self.assertEqual(render_csv(EXAMPLE_PORTS), EXAMPLE_BYTES)

    def test_sorted_by_port_number(self):
        self.assertEqual(render_csv(list(reversed(EXAMPLE_PORTS))), EXAMPLE_BYTES)

    def test_labels_kept_exactly(self):
        label = "  Ünïcode ☃ =cmd  "
        out = render_csv([{"port": 1, "label": label, "baud": 9600, "connected": True}])
        self.assertIn(label.encode("utf-8"), out)

    def test_missing_fields_become_empty_cells(self):
        out = render_csv([{"port": 4, "label": "x"}])
        self.assertEqual(out, b"port,label,baud,connected\r\n4,x,,\r\n")

    def test_null_connected_is_unknown(self):  # Amendment 2
        # The lab unit reports "connected": null for port 30 (found at T006).
        out = render_csv([{"port": 30, "label": "dev-30", "baud": 115200, "connected": None}])
        self.assertEqual(out, b"port,label,baud,connected\r\n30,dev-30,115200,unknown\r\n")

    def test_missing_connected_key_stays_empty_and_null_elsewhere_stays_empty(self):  # Amendment 2 is only for connected: null
        out = render_csv([{"port": 5, "label": None, "baud": None}])
        self.assertEqual(out, b"port,label,baud,connected\r\n5,,,\r\n")

    def test_zero_ports_is_header_only(self):
        self.assertEqual(render_csv([]), b"port,label,baud,connected\r\n")


if __name__ == "__main__":
    unittest.main()
