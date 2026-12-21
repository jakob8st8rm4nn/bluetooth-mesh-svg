# Changelog

## [1.4.0]

- Add optional, vendor-neutral per-card role, status and color overrides. Preserve topology, selection and disabled styling.

## [1.3.0]

- Expose the Python helper `node_key()` for existing stable selection keys and add `viewer.highlightKeys()` to highlight any set of devices, adapters or proxies. A mesh group picker can pass the keys of the selected group's members.
- Dim other nodes, primary connections and physical gateway regions while keeping the diagram in place. Node focus still shows its connections, and changing the highlighted set clears pinned focus.
- Skip unchanged selections and highlight sets. Highlight changes reuse the existing paths, RSSI labels and viewBox.

## [1.2.0]

- **Breaking:** Every adapter and device record now requires an explicit Boolean `disabled` field.
- Support disabled Bluetooth adapters, proxies and lights. Disabled cards are striped, and their routes are omitted.
- Center each row below the divider with a fixed horizontal gap of 76 SVG units.
- Update the example diagram to show disabled and offline equipment alongside active devices.

## [1.1.0]

- Expose stable selection keys and restore pinned viewer selections across updated snapshots.

## [1.0.0]

- Initial public release.
- Dependency-free SVG generation for logical Bluetooth mesh networks.
- Automatic layout, availability-based group colors, BLE RSSI labels and historical gateway grouping.
- Interactive JavaScript viewer and customizable display labels with English defaults.
