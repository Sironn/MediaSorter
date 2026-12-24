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

    readonly property real deckHeight: Math.max(248, Math.min(276, height * 0.305))
    readonly property var current: backend.currentInfo
    readonly property int total: backend.playlist.length
    readonly property int handledCount: backend.movedCount + backend.deletedCount + backend.removedCount
    readonly property int progressTotal: handledCount + total
    readonly property real progressRatio: progressTotal > 0 ? handledCount / progressTotal : 0
    property bool showPercent: false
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
        confirmDialog.openConfirm(root.current.name)
    }

    function requestRemove() {
        if (!root.current || !root.current.path) return
        stage.releaseMedia()
        backend.removeCurrentFromList()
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

    Shortcut { sequences: [StandardKey.Undo]; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active; onActivated: root.requestUndo() }
    Shortcut { sequence: "Space"; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active; onActivated: stage.togglePlayback() }
    Shortcut { sequence: "Left"; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active; onActivated: backend.previous() }
    Shortcut { sequence: "Right"; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active; onActivated: backend.next() }
    Shortcut { sequence: "Delete"; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active; onActivated: root.requestDelete() }
    Shortcut { sequence: "Backspace"; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active; onActivated: root.requestDelete() }
    Shortcut { sequences: ["M"]; enabled: root.visible && !confirmDialog.opened && !shortcutDialog.active && stage.canPlay; onActivated: stage.toggleMute() }

    Repeater {
        model: backend.slots
        Item {
            width: 0; height: 0
            Shortcut {
                sequence: modelData.shortcutSeq || ""
                enabled: root.visible && modelData.shortcutSeq !== ""
                         && !confirmDialog.opened && !slotDialog.opened && !shortcutDialog.active
                onActivated: root.activateSlot(modelData.index)
            }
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
                tip: "撤销上一次移动"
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
                Layout.fillWidth: true
                Layout.fillHeight: true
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
                    tip: "移到" + backend.trashName + "（需确认）"
                    tipKey: "Delete"
                    onClicked: root.requestDelete()
                }
                Item { Layout.fillWidth: true; Layout.preferredHeight: 1 }
            }

            // User-bound destination buttons on their own row
            RowLayout {
                objectName: "customRow"
                Layout.fillWidth: true
                Layout.preferredHeight: 50
                spacing: 6

                Item {
                    id: slotsArea
                    objectName: "slotsArea"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 48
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
                        delegate: SlotButton {
                            width: 166
                            height: 48
                            slotData: modelData
                            slotIndex: modelData.index
                            onMoveRequested: (index) => root.requestMove(index)
                            onBindRequested: (index) => root.bindSlot(index)
                            onShortcutRequested: (index) => root.openShortcutDialog(index)
                            onClearRequested: (index) => backend.clearSlot(index)
                            onRemoveRequested: (index) => backend.removeSlot(index)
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
                    variant: "secondary"
                    iconName: "plus"
                    text: ""
                    iconSize: 16
                    horizPad: 11
                    implicitHeight: 42
                    radius: 6
                    enabled: backend.slots.length < 8
                    Layout.alignment: Qt.AlignVCenter
                    tip: backend.slots.length < 8 ? "添加归档按钮" : "最多 8 个归档按钮"
                    onClicked: {
                        var added = backend.addSlot()
                        if (added >= 0) root.bindSlot(added)
                    }
                }

                AppButton {
                    variant: "secondary"
                    iconName: "minus"
                    text: ""
                    iconSize: 16
                    horizPad: 11
                    implicitHeight: 42
                    radius: 6
                    enabled: backend.slots.length > 0
                    Layout.alignment: Qt.AlignVCenter
                    tip: "移除最后一个归档按钮"
                    onClicked: backend.removeLastSlot()
                }
            }
        }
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
        onConfirmed: {
            stage.releaseMedia()
            backend.deleteCurrent()
        }
    }
}
