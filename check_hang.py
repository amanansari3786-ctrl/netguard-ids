"""Diagnose which test class hangs: run each independently with a hard
timeout, printing START/END lines so we can see exactly where it stops."""
import sys, time, unittest
sys.path.insert(0, ".")

CLASSES = [
    ("TestChromeTimestampConversion",        "chrome_timestamp"),
    ("TestChromeAdapterAndNormalisation",    "chrome_adapter_norm"),
    ("TestFirefoxTimestampConversion",       "firefox_timestamp"),
    ("TestCommonAdapter",                    "common_adapter"),
    ("TestForensicsAggregations",            "forensics_aggregations"),
    ("TestPreservation",                     "preservation"),
    ("TestPreserveOriginalSampleEvidence",   "preservation_sample"),
]

for cls_name, tag in CLASSES:
    import importlib
    mod = importlib.import_module("tests.test_adapters")
    cls = getattr(mod, cls_name)
    suite = unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    print(f"=> START {tag} ({cls_name})", flush=True)
    t0 = time.time()
    try:
        result = unittest.TextTestRunner(verbosity=0, stream=sys.stdout).run(suite)
        dt = time.time() - t0
        print(f"<= END   {tag}: {'OK' if result.wasSuccessful() else 'FAIL'} ran={result.testsRun} t={dt:.1f}s", flush=True)
    except Exception as e:
        dt = time.time() - t0
        print(f"<= END   {tag}: EXCEPTION {type(e).__name__}: {e} t={dt:.1f}s", flush=True)
