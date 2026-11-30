from openseat.attribution import AttributionTracker


def test_labels_start_unverified():
    a = AttributionTracker()
    label = a.new_label()
    assert label == "unknown-1"
    resolved = a.resolve(label)
    assert resolved["verified"] is False
    assert resolved["display"] == "unknown-1"
    assert resolved["verified_name"] is None


def test_name_only_via_explicit_verification():
    a = AttributionTracker()
    label = a.new_label()
    a.verify_name(label, "Priya", verified_by="host introduction")
    resolved = a.resolve(label)
    assert resolved["verified"] is True and resolved["display"] == "Priya"


def test_overlap_never_claims_a_name():
    a = AttributionTracker()
    label = a.new_label()
    a.verify_name(label, "Priya", verified_by="host introduction")
    resolved = a.resolve(label, overlap=True)
    assert resolved["verified"] is False and resolved["verified_name"] is None


def test_action_item_assigned_only_when_unambiguous_and_verified():
    a = AttributionTracker()
    l1, l2 = a.new_label(), a.new_label()
    a.verify_name(l1, "Alex", verified_by="operator")
    assert a.create_action_item("Send deck", [l1]).assignee == "Alex"
    # unverified speaker -> unassigned
    assert a.create_action_item("Book room", [l2]).assignee is None
    # two candidates -> ambiguous -> unassigned, even though one is verified
    item = a.create_action_item("Follow up", [l1, l2])
    assert item.assignee is None and item.ambiguous is True
    # explicitly ambiguous -> unassigned
    assert a.create_action_item("Decide", [l1], ambiguous=True).assignee is None
    # nobody named -> unassigned
    assert a.create_action_item("Orphan", []).assignee is None


def test_segments_preserve_labels_and_overlap():
    a = AttributionTracker()
    l1 = a.new_label()
    seg = a.add_segment(l1, "hello", 0, 500, overlap=True)
    assert seg.attribution(a)["label"] == "unknown-1"
    assert seg.attribution(a)["overlap"] is True
