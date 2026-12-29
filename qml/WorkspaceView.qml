import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs
import QtQuick.Effects
import "components"
import "theme.js" as Theme

Item {
    id: root
    objectName: "workspaceRoot"
    anchors.fill: parent

    onVisibleChanged: {
        if (!visible && dragActive) updateDrag(false, 0, 0, false)
        if (!visible) root.removingSlots = false
    }

    readonly property real deckHeight: Math.max(270, Math.min(294, height * 0.32))
    readonly property var current: backend.currentInfo
    readonly property int total: backend.playlist.length
    readonly property int handledCount: backend.movedCount + backend.deletedCount + backend.removedCount
    readonly property int progressTotal: handledCount + total
    readonly property real progressRatio: progressTotal > 0 ? handledCount / progressTotal : 0
    property bool showPercent: false

    // Workspace-only drag routing: stage = list operation, slot buttons = folder binding.
    property bool removingSlots: false
    property bool dragActive: false
    property bool dragSingleFolder: false
    property string dragZone: ""
    property int dragSlot: -1
    readonly property rect stageDropRect: {
        root.width; root.height; deck.height; topbar.height; root.deckHeight
        var p = stageSurface.mapToItem(root, 0, 0)
        return Qt.rect(p.x, p.y, stageSurface.width, stageSurface.height)
    }
    readonly property rect slotDropRect: {
        root.width; root.height; deck.height; root.deckHeight
        if (root.dragSlot < 0) return Qt.rect(0, 0, 0, 0)
        var item = slotsList.itemAtIndex(root.dragSlot)
        if (!item) return Qt.rect(0, 0, 0, 0)
        var p = item.mapToItem(root, 0, 0)
        return Qt.rect(p.x, p.y, item.width, item.height)
    }

    readonly property string indexText: {
        var n = backend.currentIndex + 1
        return (n < 10 ? "0" + n : "" + n)
    }
    readonly property string totalText: (total < 10 ? "0" + total : "" + total)
    readonly property string fileMeta: {
        var d = root.current
        if (!d || !d.path) return ""
        var parts = [d.sizeLabel || ""]
        if (d.kind === "image" && d.imageMeta) parts.push(d.imageMeta)
        if (d.kind === "video" && stage.duration > 0) parts.push(Theme.formatTime(stage.duration))
        return parts.filter(function(p) { return p !== "" }).join(" · ")
    }

    function requestMove(slotIndex) {
        stage.releaseMedia()
        backend.moveCurrent(slotIndex)
    }

    function requestUndo() {
        if (!backend.canUndo) return
        stage.releaseMedia()
        backend.undoLastMove()
    }

    function requestDelete() {
        if (!root.current || !root.current.path) return
        if (!backend.confirmDelete) {
            stage.releaseMedia()
            backend.deleteCurrent()
            return
        }
        confirmDialog.openConfirm(root.current.name)
    }

    function requestRemove() {
        if (!root.current || !root.current.path) return
        stage.releaseMedia()
        backend.removeCurrentFromList()
    }

    function requestClearQueue() {
        if (!backend.playlist.length) return
        clearDialog.openConfirm("")
    }

    function openSettings() {
        root.removingSlots = false
        if (stage.playing) stage.togglePlayback()
        backend.openSettings()
    }

    function openMediaMenu(path, px, py) {
        if (!path) return
        mediaMenu.openFor(path, px, py, root.width, root.height)
    }

    function hitTestDrop(px, py, singleFolder) {
        var sr = root.stageDropRect
        if (px >= sr.x && py >= sr.y && px <= sr.x + sr.width && py <= sr.y + sr.height)
            return { "zone": "stage", "slot": -1 }
        if (singleFolder) {
            for (var i = 0; i < backend.slots.length; ++i) {
                var item = slotsList.itemAtIndex(i)
                if (!item) continue
                var lp = item.mapFromItem(root, px, py)
                if (lp.x >= 0 && lp.y >= 0 && lp.x <= item.width && lp.y <= item.height)
                    return { "zone": "slot", "slot": i }
            }
        }
        return { "zone": "", "slot": -1 }
    }

    function updateDrag(active, px, py, singleFolder) {
        if (active) root.removingSlots = false
        root.dragActive = active
        root.dragSingleFolder = active && singleFolder
        if (!active) {
            root.dragZone = ""
            root.dragSlot = -1
        } else {
            var hit = root.hitTestDrop(px, py, root.dragSingleFolder)
            root.dragZone = hit.zone
            root.dragSlot = hit.slot
        }
        if (active && maskCanvas) maskCanvas.requestPaint()
    }

    function paintDropMask() {
        if (!maskCanvas || maskCanvas.width <= 0 || maskCanvas.height <= 0) return
        var ctx = maskCanvas.getContext("2d")
        ctx.clearRect(0, 0, maskCanvas.width, maskCanvas.height)
        ctx.fillStyle = Qt.rgba(0.906, 0.918, 0.898, 0.86)
        ctx.fillRect(0, 0, maskCanvas.width, maskCanvas.height)
        ctx.globalCompositeOperation = "destination-out"
        var sr = root.stageDropRect
        ctx.fillRect(sr.x, sr.y, sr.width, sr.height)
        if (root.dragSingleFolder) {
            for (var i = 0; i < backend.slots.length; ++i) {
                var item = slotsList.itemAtIndex(i)
                if (!item) continue
                var p = item.mapToItem(root, 0, 0)
                ctx.fillRect(p.x, p.y, item.width, item.height)
            }
        }
        ctx.globalCompositeOperation = "source-over"
    }

    function bindSlot(slotIndex) {
        if (slotIndex < 0) return
        slotDialog.slotIndex = slotIndex
        slotDialog.open()
    }

    function activateSlot(slotIndex) {
        var s = backend.slots[slotIndex]
        if (!s) return
        if (s.bound && s.available) root.requestMove(slotIndex)
        else root.bindSlot(slotIndex)
    }

    function openShortcutDialog(slotIndex) {
        if (slotIndex < 0 || slotIndex >= backend.slots.length) return
        shortcutDialog.openFor(slotIndex, backend.slots[slotIndex])
    }

    readonly property bool shortcutBlocked: confirmDialog.opened || clearDialog.opened
                                            || slotDialog.opened || shortcutDialog.active
                                            || mediaMenu.opened

    Shortcut { sequences: [StandardKey.Undo]; enabled: root.visible && !root.shortcutBlocked; onActivated: root.requestUndo() }
    Shortcut { sequence: "Space"; enabled: root.visible && !root.shortcutBlocked; onActivated: stage.togglePlayback() }
    Shortcut { sequence: "Left"; enabled: root.visible && !root.shortcutBlocked; onActivated: backend.previous() }
    Shortcut { sequence: "Right"; enabled: root.visible && !root.shortcutBlocked; onActivated: backend.next() }
    Shortcut { sequence: "Delete"; enabled: root.visible && !root.shortcutBlocked; onActivated: root.requestDelete() }
    Shortcut { sequence: "Backspace"; enabled: root.visible && !root.shortcutBlocked; onActivated: root.requestDelete() }
    Shortcut { sequence: "X"; enabled: root.visible && !root.shortcutBlocked; onActivated: root.requestRemove() }
    Shortcut { sequences: ["M"]; enabled: root.visible && !root.shortcutBlocked && stage.canPlay; onActivated: stage.toggleMute() }

    Repeater {
        model: backend.slots
        Item {
            width: 0; height: 0
            Shortcut {
                sequence: modelData.shortcutSeq || ""
                enabled: root.visible && !root.removingSlots && modelData.shortcutSeq !== "" && !root.shortcutBlocked
                onActivated: root.activateSlot(modelData.index)
            }
        }
    }

    Connections {
        target: backend
        function onPageChanged() { root.removingSlots = false }
        function onSlotsChanged() {
            if (backend.slots.length === 0) root.removingSlots = false
        }
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.paper
    }

    Rectangle {
        anchors.top: parent.top
        anchors.left: parent.left
        height: 2
        width: parent.width * (root.total > 0 ? (backend.currentIndex + 1) / root.total : 0)
        color: Theme.cobalt
        z: 200
        Behavior on width { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
    }

    Item {
        id: topbar
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 58
        z: 20

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            anchors.topMargin: 8
            spacing: 10

            BrandMark { size: 26; Layout.alignment: Qt.AlignVCenter }
            Text {
                text: "MediaSorter"
                color: Theme.ink
                font.pixelSize: 17
                font.weight: Font.DemiBold
                Layout.alignment: Qt.AlignVCenter
            }
            Rectangle {
                width: 1
                height: 18
                color: Theme.lineStrong
                Layout.leftMargin: 3
                Layout.rightMargin: 3
                Layout.alignment: Qt.AlignVCenter
            }
            Rectangle {
                width: kindText.implicitWidth + 14
                height: 22
                radius: 3
                color: Theme.cobaltSoft
                Layout.alignment: Qt.AlignVCenter
                Text {
                    id: kindText
                    anchors.centerIn: parent
                    text: root.current.label || ""
                    color: Theme.cobaltDeep
                    font.family: backend.monoFamily
                    font.pixelSize: 10
                    font.weight: Font.DemiBold
                    font.letterSpacing: 0.4
                }
            }
            Column {
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignVCenter
                spacing: 1
                Text {
                    width: parent.width
                    text: root.current.name || ""
                    color: Theme.ink
                    font.pixelSize: 14
                    font.weight: Font.DemiBold
                    elide: Text.ElideMiddle
                }
                Text {
                    width: parent.width
                    text: root.fileMeta
                    color: Theme.inkFaint
                    font.pixelSize: 10
                    elide: Text.ElideRight
                }
            }

            Item {
                Layout.alignment: Qt.AlignVCenter
                Layout.rightMargin: 6
                Layout.preferredWidth: counterRow.implicitWidth
                Layout.preferredHeight: 34

                Row {
                    id: counterRow
                    anchors.centerIn: parent
                    // Menlo's line box rides ~2px higher than the sans button labels;
                    // nudge the counter down so all three share one visual baseline.
                    anchors.verticalCenterOffset: 2
                    spacing: 4
                    Text {
                        text: root.indexText
                        color: Theme.ink
                        font.family: backend.monoFamily
                        font.pixelSize: 13
                        font.weight: Font.DemiBold
                        anchors.baseline: totalLabel.baseline
                    }
                    Text {
                        id: totalLabel
                        text: "/ " + root.totalText
                        color: Theme.inkFaint
                        font.family: backend.monoFamily
                        font.pixelSize: 11
                    }
                }
            }
                AppButton {
                text: "撤销"
                iconName: "undo"
                variant: "ghost"
                iconSize: 14
                horizPad: 10
                implicitHeight: 34
                fontPx: 12
                enabled: backend.canUndo
                Layout.alignment: Qt.AlignVCenter
                tip: "撤销上一步操作"
                tipKey: backend.undoKeyLabel
                tipBelow: true
                onClicked: root.requestUndo()
            }
                AppButton {
                text: "添加"
                iconName: "plus"
                variant: "ghost"
                iconSize: 14
                horizPad: 10
                implicitHeight: 34
                fontPx: 12
                enabled: !backend.scanning
                Layout.alignment: Qt.AlignVCenter
                tip: "添加文件（文件夹可直接拖入）"
                tipBelow: true
                onClicked: addFileDialog.open()
            }
                AppButton {
                objectName: "clearQueueButton"
                text: "清空队列"
                iconName: "close"
                variant: "ghost"
                iconSize: 13
                horizPad: 10
                implicitHeight: 34
                fontPx: 12
                enabled: backend.playlist.length > 0 && !backend.scanning
                Layout.alignment: Qt.AlignVCenter
                tip: "清空当前队列（不删除文件）"
                tipBelow: true
                onClicked: root.requestClearQueue()
            }
                AppButton {
                objectName: "settingsButton"
                text: ""
                iconName: "settings"
                variant: "ghost"
                iconSize: 16
                horizPad: 10
                implicitHeight: 34
                radius: 6
                Layout.alignment: Qt.AlignVCenter
                tip: "设置"
                tipBelow: true
                onClicked: root.openSettings()
            }
        }
    }

    // ------------------------------- stage -------------------------------
    Item {
        id: stageWrap
        anchors.top: topbar.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: deck.top
        anchors.leftMargin: 20
        anchors.rightMargin: 20
        anchors.topMargin: 4
        anchors.bottomMargin: 10

        Canvas {
            id: cropMarks
            anchors.fill: parent
            z: 2
            opacity: 0.9
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = Theme.cobalt
                ctx.lineWidth = 1.6
                var x0 = 0.5, y0 = 0.5, x1 = width - 0.5, y1 = height - 0.5
                var L = 10
                ctx.beginPath()
                ctx.moveTo(x0, y0 + L); ctx.lineTo(x0, y0); ctx.lineTo(x0 + L, y0)
                ctx.moveTo(x1 - L, y0); ctx.lineTo(x1, y0); ctx.lineTo(x1, y0 + L)
                ctx.moveTo(x1, y1 - L); ctx.lineTo(x1, y1); ctx.lineTo(x1 - L, y1)
                ctx.moveTo(x0 + L, y1); ctx.lineTo(x0, y1); ctx.lineTo(x0, y1 - L)
                ctx.stroke()
            }
        }

        RectangularShadow {
            anchors.fill: stageSurface
            radius: stageSurface.radius
            blur: 30
            offset.y: 10
            spread: 1
            color: "#38212E35"
        }

        Rectangle {
            id: stageSurface
            anchors.fill: parent
            anchors.margins: 5
            radius: 5
            color: Theme.stage
            clip: true

            MediaStage {
                id: stage
                anchors.fill: parent
                onContextMenuRequested: (x, y) => {
                    if (!root.current || !root.current.path) return
                    var p = stage.mapToItem(root, x, y)
                    root.openMediaMenu(root.current.path, p.x, p.y)
                }
            }
        }
    }

    // ------------------------------- deck -------------------------------
    Rectangle {
        id: deck
        objectName: "deck"
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: root.deckHeight
        color: Theme.deck
        z: 10

        Rectangle {
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            height: 1
            color: Theme.line
        }

        ColumnLayout {
            objectName: "deckLayout"
            anchors.fill: parent
            anchors.leftMargin: 24
            anchors.rightMargin: 24
            anchors.topMargin: 10
            anchors.bottomMargin: 12
            spacing: 6

            // Progress of the whole sorting batch, paired with the preview strip
            RowLayout {
                objectName: "progressRow"
                Layout.fillWidth: true
                Layout.preferredHeight: 16
                spacing: 8

                Row {
                    spacing: 6
                    Layout.alignment: Qt.AlignVCenter
                    Text {
                        text: "待整理"
                        color: Theme.inkSoft
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: backend.playlist.length + " 项"
                        color: Theme.inkFaint
                        font.family: backend.monoFamily
                        font.pixelSize: 10
                    }
                }

                Item { Layout.fillWidth: true }

                Text {
                    text: "整理进度"
                    color: Theme.inkFaint
                    font.pixelSize: 11
                    Layout.alignment: Qt.AlignVCenter
                }
                Rectangle {
                    Layout.preferredWidth: 150
                    Layout.preferredHeight: 4
                    radius: 2
                    color: "#D6DDD7"
                    Layout.alignment: Qt.AlignVCenter
                    Rectangle {
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        width: parent.width * root.progressRatio
                        radius: 2
                        color: Theme.cobalt
                        Behavior on width { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
                    }
                }
                Rectangle {
                    id: countToggle
                    objectName: "progressCount"
                    Layout.preferredWidth: 52
                    Layout.preferredHeight: 22
                    Layout.alignment: Qt.AlignVCenter
                    radius: 4
                    color: countArea.containsMouse ? Qt.rgba(0.07, 0.09, 0.1, 0.06) : "transparent"

                    Text {
                        anchors.centerIn: parent
                        text: root.showPercent
                              ? Math.round(root.progressRatio * 100) + "%"
                              : root.handledCount + " / " + root.progressTotal
                        color: countArea.containsMouse ? Theme.ink : Theme.inkSoft
                        font.family: backend.monoFamily
                        font.pixelSize: 10
                    }

                    MouseArea {
                        id: countArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onEntered: countTipTimer.restart()
                        onExited: {
                            countTipTimer.stop()
                            countTip.close()
                        }
                        onClicked: {
                            root.showPercent = !root.showPercent
                            countTip.close()
                            countTipTimer.restart()
                        }
                    }

                    Timer {
                        id: countTipTimer
                        interval: 420
                        repeat: false
                        onTriggered: {
                            if (countArea.containsMouse) {
                                countTip.showFor(
                                    countToggle,
                                    root.showPercent ? "点击切换为数字进度" : "点击切换为百分比进度",
                                    "",
                                    false
                                )
                            }
                        }
                    }

                    TipBubble {
                        id: countTip
                        owner: countToggle
                    }
                }
            }

            Filmstrip {
                id: filmstrip
                Layout.fillWidth: true
                Layout.fillHeight: true
                onContextMenuRequested: (index, fx, fy) => {
                    var entry = backend.playlist[index]
                    if (!entry) return
                    var p = filmstrip.mapToItem(root, fx, fy)
                    root.openMediaMenu(entry.path, p.x, p.y)
                }
            }

            // Fixed transport / list actions on their own row
            RowLayout {
                objectName: "fixedRow"
                Layout.fillWidth: true
                Layout.preferredHeight: 42
                spacing: 6

                // Equal spacers keep the fixed action cluster centred in the row.
                Item { Layout.fillWidth: true; Layout.preferredHeight: 1 }

                AppButton {
                    text: "上一个"
                    iconName: "previous"
                    variant: "ghost"
                    iconSize: 15
                    horizPad: 10
                    implicitHeight: 40
                    fontPx: 12
                    enabled: backend.currentIndex > 0
                    Layout.alignment: Qt.AlignVCenter
                    tip: backend.currentIndex > 0 ? "上一个" : "已经是第一个"
                    tipKey: backend.currentIndex > 0 ? "←" : ""
                    onClicked: backend.previous()
                }

                AppButton {
                    id: playButton
                    text: stage.playing ? "暂停" : "开始"
                    iconName: stage.playing ? "pause" : "play"
                    variant: stage.playing ? "dark" : "primary"
                    strong: true
                    iconSize: 15
                    horizPad: 19
                    implicitHeight: 42
                    fontPx: 13
                    enabled: stage.canPlay
                    Layout.alignment: Qt.AlignVCenter
                    tip: !stage.hasVideo
                         ? "仅视频可播放，照片没有播放控制"
                         : (stage.failed ? "视频无法播放" : (stage.playing ? "暂停" : "开始播放"))
                    tipKey: stage.hasVideo && !stage.failed ? "空格" : ""
                    onClicked: stage.togglePlayback()
                }

                AppButton {
                    text: "下一个"
                    iconName: "next"
                    variant: "ghost"
                    iconSize: 15
                    horizPad: 10
                    implicitHeight: 40
                    fontPx: 12
                    enabled: backend.currentIndex < backend.playlist.length - 1
                    Layout.alignment: Qt.AlignVCenter
                    tip: backend.currentIndex < backend.playlist.length - 1 ? "下一个" : "已经是最后一个"
                    tipKey: backend.currentIndex < backend.playlist.length - 1 ? "→" : ""
                    onClicked: backend.next()
                }

                Rectangle {
                    width: 1
                    height: 22
                    color: Theme.line
                    Layout.leftMargin: 4
                    Layout.rightMargin: 4
                    Layout.alignment: Qt.AlignVCenter
                }

                AppButton {
                    text: "移除"
                    iconName: "minusCircle"
                    variant: "ghost"
                    iconSize: 15
                    horizPad: 10
                    implicitHeight: 40
                    fontPx: 12
                    enabled: !!root.current.path
                    Layout.alignment: Qt.AlignVCenter
                    tip: "仅从列表移除，不删除文件"
                    tipKey: "X"
                    onClicked: root.requestRemove()
                }

                AppButton {
                    text: "删除"
                    iconName: "trash"
                    variant: "quietDanger"
                    iconSize: 15
                    horizPad: 10
                    implicitHeight: 40
                    fontPx: 12
                    enabled: !!root.current.path
                    Layout.alignment: Qt.AlignVCenter
                    tip: backend.confirmDelete ? "移到" + backend.trashName + "（需确认）" : "移到" + backend.trashName
                    tipKey: "Delete"
                    onClicked: root.requestDelete()
                }
                Item { Layout.fillWidth: true; Layout.preferredHeight: 1 }
            }

            // User-bound destination buttons on their own row
            RowLayout {
                objectName: "customRow"
                Layout.fillWidth: true
                Layout.preferredHeight: 60
                spacing: 6

                Item {
                    id: slotsArea
                    objectName: "slotsArea"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 60
                    Layout.alignment: Qt.AlignVCenter
                    clip: true

                    ListView {
                        id: slotsList
                        anchors.fill: parent
                        orientation: ListView.Horizontal
                        spacing: 8
                        clip: true
                        model: backend.slots
                        boundsBehavior: Flickable.StopAtBounds
                        delegate: Item {
                            width: 166
                            height: 60

                            SlotButton {
                                y: 6
                                width: 166
                                height: 48
                                slotData: modelData
                                slotIndex: modelData.index
                                removing: root.removingSlots
                                dropReady: root.dragActive && root.dragSingleFolder
                                dropHovered: root.dragActive && root.dragSingleFolder && root.dragSlot === modelData.index
                                onMoveRequested: (index) => root.requestMove(index)
                                onBindRequested: (index) => root.bindSlot(index)
                                onShortcutRequested: (index) => root.openShortcutDialog(index)
                                onClearRequested: (index) => backend.clearSlot(index)
                                onRemoveRequested: (index) => backend.removeSlot(index)
                            }
                        }
                    }

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        anchors.left: parent.left
                        anchors.leftMargin: 2
                        visible: backend.slots.length === 0
                        text: "还没有归档按钮，点击右侧 + 绑定一个文件夹"
                        color: Theme.inkFaint
                        font.pixelSize: 12
                    }
                }

                AppButton {
                    objectName: "addSlotButton"
                    variant: "secondary"
                    iconName: "plus"
                    text: ""
                    iconSize: 16
                    horizPad: 11
                    implicitHeight: 42
                    radius: 6
                    enabled: backend.slots.length < 8 && !root.removingSlots
                    Layout.alignment: Qt.AlignVCenter
                    tip: backend.slots.length < 8 ? "添加归档按钮" : "最多 8 个归档按钮"
                    onClicked: {
                        if (root.removingSlots) return
                        var added = backend.addSlot()
                        if (added >= 0) root.bindSlot(added)
                    }
                }

                AppButton {
                    objectName: "removeSlotModeButton"
                    variant: "secondary"
                    iconName: "minus"
                    text: ""
                    iconSize: 16
                    horizPad: 11
                    implicitHeight: 42
                    radius: 6
                    enabled: backend.slots.length > 0
                    Layout.alignment: Qt.AlignVCenter
                    tip: root.removingSlots ? "退出移除模式" : "移除归档按钮"
                    onClicked: root.removingSlots = !root.removingSlots
                }
            }
        }
    }

    // Drag feedback: mask everything except the stage and (for a single folder)
    // existing destination buttons.
    Item {
        id: dragOverlay
        objectName: "workspaceDragOverlay"
        anchors.fill: parent
        visible: root.dragActive
        z: 500

        Canvas {
            id: maskCanvas
            anchors.fill: parent
            onPaint: root.paintDropMask()
            onWidthChanged: requestPaint()
            onHeightChanged: requestPaint()
        }

        Rectangle {
            id: stageDropRing
            visible: root.dragActive
            x: root.stageDropRect.x
            y: root.stageDropRect.y
            width: root.stageDropRect.width
            height: root.stageDropRect.height
            radius: 5
            color: "transparent"
            border.width: 2
            border.color: Theme.cobalt
            z: 2

            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 22
                width: stageHintRow.implicitWidth + 28
                height: 38
                radius: 6
                color: "#151D20"
                border.width: 1
                border.color: Qt.rgba(1, 1, 1, 0.14)

                Row {
                    id: stageHintRow
                    anchors.centerIn: parent
                    spacing: 8
                    Icon {
                        name: "arrowDown"
                        size: 15
                        color: "#B9C9FF"
                        weight: 1.8
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: backend.dropMode === "replace"
                              ? "松手，替换当前待整理列表"
                              : "松手，加入待整理列表"
                        color: Theme.cream
                        font.pixelSize: 13
                        font.weight: Font.DemiBold
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }
        }

        Rectangle {
            id: slotDropHint
            visible: root.dragSlot >= 0
            x: Math.max(14, Math.min(root.width - width - 14,
                   root.slotDropRect.x + (root.slotDropRect.width - width) / 2))
            y: root.slotDropRect.y - height - 8
            width: slotHintRow.implicitWidth + 26
            height: 36
            radius: 6
            color: "#151D20"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.14)
            z: 3

            Row {
                id: slotHintRow
                anchors.centerIn: parent
                spacing: 8
                Icon {
                    name: "folder"
                    size: 15
                    color: "#B9C9FF"
                    weight: 1.8
                    anchors.verticalCenter: parent.verticalCenter
                }
                Text {
                    text: "松手，绑定到按钮 " + (root.dragSlot + 1)
                    color: Theme.cream
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }
    }

    MediaMenu {
        id: mediaMenu
        objectName: "mediaMenu"
        labelText: backend.revealLabel
        onRevealRequested: (path) => backend.revealFile(path)
    }

    FolderDialog {
        id: slotDialog
        property int slotIndex: -1
        title: "选择归档文件夹"
        onAccepted: {
            if (slotIndex >= 0) backend.setSlotFolder(slotIndex, selectedFolder)
            slotIndex = -1
        }
        onRejected: slotIndex = -1
    }

    FileDialog {
        id: addFileDialog
        title: "添加照片或视频"
        fileMode: FileDialog.OpenFiles
        nameFilters: [backend.mediaFilter, "所有文件 (*)"]
        onAccepted: backend.handleDrop(selectedFiles)
    }

    ShortcutDialog {
        id: shortcutDialog
        objectName: "shortcutDialog"
        onConfirmed: (index, sequence) => backend.setSlotShortcut(index, sequence)
        onResetRequested: (index) => backend.resetSlotShortcut(index)
    }

    ConfirmDialog {
        id: confirmDialog
        objectName: "confirmDialog"
        titleText: "删除这个文件？"
        bodyText: "文件会移到" + backend.trashName + "，之后仍可从那里恢复。"
        confirmText: "移到" + backend.trashName
        showDontAskAgain: true
        onConfirmed: {
            if (confirmDialog.dontAskAgain) backend.setConfirmDelete(false)
            stage.releaseMedia()
            backend.deleteCurrent()
        }
    }

    ConfirmDialog {
        id: clearDialog
        objectName: "clearQueueDialog"
        titleText: "清空当前队列？"
        bodyText: "会清空待处理列表并清除本次进度记录，不会删除任何文件。"
        confirmText: "清空队列"
        iconName: "warning"
        onConfirmed: {
            stage.releaseMedia()
            backend.clearQueue()
        }
    }
}
