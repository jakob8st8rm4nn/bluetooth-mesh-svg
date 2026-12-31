# Changelog

## [1.5.0]

- Redesign device and adapter cards with neutral surfaces, status-colored borders and dots, and separate labels and values for mesh IDs and MAC addresses. Device cards measure 340 × 184 SVG units and adapter cards measure 340 × 162.
- Add an optional `icon` field for devices and adapters. Bundle four Material Design Icons for lights, Bluetooth adapters, remote controls and motion sensors. Include the Apache-2.0 license and attribution for the icons alongside the MIT license for the code.
- Support CSS custom properties for the diagram, cards, icons, dividers, status text and BLE RSSI labels. Preserve explicit per-card color overrides and the default red (`#bb656a`) for offline and unreachable status text.
- Draw BLE and dashed mesh connections at a common width of 3.2 SVG units. Preserve the 76-unit spacing and centered rows below the network separator.
- Mark pinned nodes with a 10% tint in the card border color and a 2.4-unit border. Keep hover and group highlighting independent of the pinned selection.
- Expose the mounted SVG as a group of keyboard-accessible buttons with `aria-pressed` for pinned nodes. Keep the image role for static SVGs.
- Update the example diagram and interactive explorer. Test preview generation, card geometry, theme overrides and selection.

## [1.5.0.dev8] — card spacing

- Increase the gap below the card header divider by 8 SVG units for all nodes. Mesh device and adapter cards are 184 and 162 units tall respectively; header positions, metadata row spacing, bottom inset, width, colors, selection behavior and routing algorithms remain unchanged. Recalculate graph geometry for the taller cards and regenerate the example assets.

## [1.5.0.dev7] — selected-card tint

- Replace the glow with an overlay using the existing node border color at 10% fill opacity. Retain the 2.4-unit selected border, card dimensions, hit boxes, theme colors, disabled stripes, routing, dimming and selection behavior.

## [1.5.0.dev6] — restrained selection halo

- Reduce the selected-node glow from 60% to 20% opacity, the halo stroke from 6 to 4 SVG units and the Gaussian blur from 3.2 to 2.5 SVG units. Keep the 2.4-unit selected border, all colors, node/route geometry, dimming and selection behavior unchanged.

## [1.5.0.dev5] — palette consistency

- Restore the original red (`#bb656a`) for default offline/unreachable status text, matching the status dot, card outline, selection halo, red links and red group-gradient endpoint. Retain the optional theme properties and all other Dev4 fixes. Regenerate preview assets and update regression tests and documentation.

## [1.5.0.dev4] — local design review

- Add independently configurable semantic text colors for status labels and BLE RSSI, including labels recreated by the viewer. Improve dark red text contrast; preserve the existing dot, border, group and route colors.
- Give the mounted SVG an accessible group role while retaining the static image role.
- Correct package license metadata for the MIT code and Apache-2.0 icons, release and theme documentation, and add regression checks for the generated README preview, theme overrides and contrast. Regenerate the static SVG and interactive example.

## [1.5.0.dev3] — local design preview

- Use a common 3.2-unit width for BLE and mesh routes; retain their colors, dash patterns and routing.
- Replace the pinned selection outline with a static soft halo in the card border color and a slightly stronger 2.4-unit border. Hover and group highlights remain independent of pinned selection.

## [1.5.0.dev2] — local design preview

- Use a neutral dark canvas and library-owned CSS theme properties with standalone fallbacks. Host applications map their own theme variables externally.
- Increase BLE link width to 4 SVG units and dashed mesh link width to 3.2 SVG units. Preserve colors, dash patterns, group gradients, topology and selection.
- Regenerate the README SVG and interactive example.

## [1.5.0.dev1] — local design preview

- Redesign node cards with neutral surfaces, color-coded borders and status dots, a shared icon tile, separate metadata fields and larger consistent dimensions. Preserve striped disabled cards, group gradients, route semantics and routing algorithms.
- Bundle four optional MDI icon paths and their license notices.
- Add a neutral outline for pinned nodes, distinct from transient hover. Regenerate the original README example.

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
