from xml.etree.ElementTree import Element, SubElement, indent, tostring

from lib.io import write_text


def write_junit(path, results):
    failures = sum(result.decision != "PASS" for result in results.values())
    suite = Element("testsuite", name="contracts", tests=str(len(results)), failures=str(failures))
    for name, result in results.items():
        test = SubElement(suite, "testcase", name=name, classname="contract_gate")
        SubElement(test, "system-out").text = f"{result.reason} / {result.fixture_check}"
        if result.decision != "PASS":
            SubElement(test, "failure", message=result.reason).text = result.reason
    indent(suite)
    write_text(path, tostring(suite, encoding="unicode") + "\n")
