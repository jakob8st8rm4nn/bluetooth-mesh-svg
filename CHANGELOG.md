# Changelog

## [1.5.0]

- Redesign device and adapter cards with neutral surfaces, status-colored borders and dots, and separate labels and values for mesh IDs and MAC addresses. Device cards measure 340 × 184 SVG units and adapter cards measure 340 × 162.
- Add an optional `icon` field for devices and adapters. Bundle four Material Design Icons for lights, Bluetooth adapters, remote controls and motion sensors. Include the Apache-2.0 license and attribution for the icons alongside the MIT license for the code.
- Support CSS custom properties for the diagram, cards, icons, dividers, status text and BLE RSSI labels. Preserve explicit per-card color overrides and the default red (`#bb656a`) for offline and unreachable status text.
- Draw BLE and dashed mesh connections at a common width of 3.2 SVG units. Preserve the 76-unit spacing and centered rows below the network separator.
- Mark pinned nodes with a 10% tint in the card border color and a 2.4-unit border. Keep hover and group highlighting independent of the pinned selection.
- Expose the mounted SVG as a group of keyboard-accessible buttons with `aria-pressed` for pinned nodes. Keep the image role for static SVGs.
- Serialize sampled BLE path lengths and RSSI label coordinates at six-decimal precision to keep the generated README preview reproducible across supported Python versions, without changing its layout.
- Update the example diagram and interactive explorer. Test preview generation, card geometry, theme overrides and selection.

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
