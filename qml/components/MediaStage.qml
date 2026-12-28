import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtMultimedia
import "../theme.js" as Theme

Item {
    id: root
    objectName: "mediaStage"

    signal contextMenuRequested(real x, real y)

    property var info: backend.currentInfo
    property bool videoReady: false
    property bool playing: false
    property bool failed: false
    property bool loading: false
    property bool hasPlayed: false
    property string posterUrl: ""
    property bool mediaInhibited: false
    property string imageState: "idle"
    property string errorDetail: ""
    property real position: 0
    property real duration: 0
    property real volume: backend.volume
    property bool muted: backend.muted

    readonly property bool hasVideo: !!info && info.kind === "video"
    readonly property bool hasImage: !!info && info.kind === "image"
    readonly property bool canPlay: hasVideo && videoReady && !failed
    readonly property bool effectivelyFailed: hasVideo ? failed : (hasImage && imageState === "error")
    readonly property bool showLoading: hasVideo
                                           ? (loading && !videoReady && !failed)
                                           : (hasImage && imageState === "loading")
    readonly property bool mediaVisible: hasVideo ? (videoReady && !failed)
                                                   : (hasImage && imageState === "ready")
    readonly property real dpr: Screen.devicePixelRatio || 1
    readonly property int targetW: Math.min(4096, Math.max(320, Math.round(Math.max(1, width) * dpr)))
    readonly property int targetH: Math.min(4096, Math.max(240, Math.round(Math.max(1, height) * dpr)))
    readonly property string kindLabel: hasVideo ? "VIDEO" : "PHOTO"
    readonly property string formatLabel: info && info.label ? info.label : ""
    readonly property string errorTitle: hasVideo ? "这段视频暂时无法播放" : "这张图片无法显示"
    readonly property string errorBody: hasVideo
        ? "文件可能已损坏，或使用了本机解码器不支持的编码。你仍然可以移动或删除它。"
        : "文件可能已损坏，或格式暂时不受支持。你仍然可以移动或删除它。"

    function loadCurrent() {
        var data = backend.currentInfo || {}
        player.stop()
        player.source = ""
        hasPlayed = false
        posterUrl = ""
        playing = false
        videoReady = false
        failed = false
        loading = false
        mediaInhibited = false
        errorDetail = ""
        position = 0
        duration = 0
        if (!data || !data.path) {
            imageState = "idle"
            return
        }
        if (data.kind === "video") {
            imageState = "idle"
            loading = true
            posterUrl = backend.cachedVideoCover(data.path) || ""
            backend.requestVideoCover(data.path)
            player.source = data.fileUrl
        } else {
            imageState = "loading"
        }
    }

    function releaseMedia() {
        mediaInhibited = true
        player.stop()
        player.source = ""
        hasPlayed = false
        posterUrl = ""
        playing = false
        videoReady = false
        loading = false
        imageState = "idle"
        position = 0
        duration = 0
    }

    function togglePlayback() {
        if (!canPlay) return
        if (player.playbackState === MediaPlayer.PlayingState) {
            player.pause()
        } else {
            if (duration > 0 && position >= duration - 80) player.setPosition(0)
            player.play()
        }
    }

    function seekRatio(ratio) {
        if (!hasVideo || duration <= 0) return
        var target = Math.max(0, Math.min(duration, Math.round(ratio * duration)))
        hasPlayed = true
        player.setPosition(target)
        position = target
    }

    function setVolume(value) {
        volume = Math.max(0, Math.min(1, value))
        if (muted && volume > 0) muted = false
        saveTimer.restart()
    }

    function toggleMute() {
        muted = !muted
        scheduleSave()
    }

    function scheduleSave() {
        backend.savePlayback(volume, muted)
    }

    function handleImageStatus(status) {
        if (!hasImage || mediaInhibited) return
        if (status === Image.Ready) imageState = "ready"
        else if (status === Image.Error) imageState = "error"
        else if (status === Image.Loading) imageState = "loading"
    }

    function handleMediaStatus(status) {
        if (!hasVideo || mediaInhibited || failed) return
        if (status === MediaPlayer.LoadedMedia || status === MediaPlayer.BufferedMedia) {
            if (!videoReady) {
                videoReady = true
                loading = false
                // Stay paused on load: never auto-play. A cached cover frame
                // acts as the poster until the user presses 开始.
                player.pause()
            }
        } else if (status === MediaPlayer.EndOfMedia) {
            playing = false
        } else if (status === MediaPlayer.StalledMedia) {
            loading = true
        } else if (status === MediaPlayer.InvalidMedia) {
            failed = true
            loading = false
        }
    }

    Component.onCompleted: loadCurrent()

    Connections {
        target: backend
        function onCurrentChanged() { root.loadCurrent() }
        function onVideoCoverReady(path, url) {
            if (root.hasVideo && root.info.path === path) root.posterUrl = url
        }
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.stage
    }

    MediaPlayer {
        id: player
        audioOutput: audioOut
        videoOutput: videoOut
        onPlaybackStateChanged: (state) => {
            root.playing = (state === MediaPlayer.PlayingState)
            if (state === MediaPlayer.PlayingState) {
                root.hasPlayed = true
                if (root.loading) root.loading = false
            }
        }
        onMediaStatusChanged: (status) => root.handleMediaStatus(status)
        onPositionChanged: (pos) => { root.position = pos }
        onDurationChanged: (dur) => { root.duration = dur }
        onErrorOccurred: (error, errorString) => {
            if (error === MediaPlayer.NoError || !root.hasVideo) return
            root.failed = true
            root.loading = false
            root.videoReady = false
            root.playing = false
            root.posterUrl = ""
            root.errorDetail = errorString || ""
        }
    }

    AudioOutput {
        id: audioOut
        volume: root.volume
        muted: root.muted
    }

    VideoOutput {
        id: videoOut
        anchors.fill: parent
        fillMode: VideoOutput.PreserveAspectFit
        visible: root.hasVideo && root.videoReady && !root.failed
    }

    // Still poster until the first deliberate play: no auto-play or audio blip.
    Image {
        anchors.fill: parent
        visible: root.hasVideo && root.videoReady && !root.failed && !root.hasPlayed
                 && root.posterUrl !== "" && status === Image.Ready
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        cache: true
        smooth: true
        source: root.posterUrl
        sourceSize: Qt.size(root.targetW, root.targetH)
    }

    Loader {
        id: rasterLoader
        anchors.fill: parent
        active: !root.mediaInhibited && root.hasImage
                && (root.info.render === "raster" || root.info.render === "vector")
        sourceComponent: Component {
            Image {
                anchors.fill: parent
                fillMode: Image.PreserveAspectFit
                asynchronous: true
                cache: false
                smooth: true
                source: root.info.render === "vector" ? root.info.fileUrl : root.info.imageUrl
                sourceSize: Qt.size(root.targetW, root.targetH)
                onStatusChanged: root.handleImageStatus(status)
            }
        }
    }

    Loader {
        id: animatedLoader
        anchors.fill: parent
        active: !root.mediaInhibited && root.hasImage && root.info.render === "animated"
        sourceComponent: Component {
            AnimatedImage {
                anchors.fill: parent
                fillMode: Image.PreserveAspectFit
                asynchronous: true
                cache: false
                playing: true
                source: root.info.fileUrl
                onStatusChanged: root.handleImageStatus(status)
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        enabled: root.canPlay
        z: 2
        cursorShape: root.canPlay ? Qt.PointingHandCursor : Qt.ArrowCursor
        onClicked: root.togglePlayback()
    }

    // Media type tag, top-left
    Rectangle {
        z: 30
        x: 16
        y: 14
        width: tagText.implicitWidth + 16
        height: 22
        radius: 3
        color: Qt.rgba(0, 0, 0, 0.48)
        visible: root.mediaVisible
        Text {
            id: tagText
            anchors.centerIn: parent
            text: root.kindLabel + " / " + root.formatLabel
            color: Qt.rgba(1, 1, 1, 0.82)
            font.family: backend.monoFamily
            font.pixelSize: 10
            font.letterSpacing: 1.1
        }
    }

    // Loading state
    Rectangle {
        z: 40
        anchors.fill: parent
        color: Theme.stage
        visible: root.showLoading
        Column {
            anchors.centerIn: parent
            spacing: 14
            Rectangle {
                width: 184
                height: 2
                radius: 1
                color: "#243035"
                clip: true
                Rectangle {
                    id: loadDash
                    width: 58
                    height: 2
                    radius: 1
                    color: Theme.cobaltBright
                    NumberAnimation on x {
                        from: -58
                        to: 184
                        duration: 1150
                        loops: Animation.Infinite
                        easing.type: Easing.InOutQuad
                    }
                }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.hasVideo ? "正在准备视频…" : "正在打开影像…"
                color: "#A4B0B4"
                font.pixelSize: 12
                font.letterSpacing: 0.4
            }
        }
    }

    // Error state
    Rectangle {
        z: 50
        anchors.fill: parent
        color: Theme.stage
        visible: root.effectivelyFailed
        MouseArea { anchors.fill: parent }
        Column {
            anchors.centerIn: parent
            width: Math.min(400, root.width - 64)
            spacing: 10
            Icon {
                anchors.horizontalCenter: parent.horizontalCenter
                name: "warning"
                size: 30
                color: "#DD8D73"
                weight: 1.6
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.errorTitle
                color: Theme.cream
                font.pixelSize: 20
                font.weight: Font.DemiBold
            }
            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: root.errorBody
                color: "#98A5A9"
                font.pixelSize: 13
                lineHeight: 1.55
                wrapMode: Text.Wrap
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.errorDetail !== ""
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: root.errorDetail
                color: "#627277"
                font.family: backend.monoFamily
                font.pixelSize: 10
                elide: Text.ElideRight
            }
        }
    }

    // Video transport overlay
    Item {
        id: videoPanel
        z: 20
        visible: root.hasVideo && root.videoReady && !root.failed
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 88

        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 1.0; color: Qt.rgba(0.015, 0.025, 0.03, 0.88) }
            }
        }

        RowLayout {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.leftMargin: 18
            anchors.rightMargin: 18
            anchors.bottomMargin: 13
            spacing: 10

            Text {
                text: Theme.formatTime(root.position)
                color: Theme.cream
                font.family: backend.monoFamily
                font.pixelSize: 11
                Layout.minimumWidth: 40
            }

            SeekBar {
                Layout.fillWidth: true
                Layout.preferredHeight: 22
                value: root.duration > 0 ? root.position / root.duration : 0
                interactive: true
                onSeek: (ratio) => root.seekRatio(ratio)
            }

            Text {
                text: root.duration > 0 ? Theme.formatTime(root.duration) : "--:--"
                color: Qt.rgba(0.96, 0.95, 0.91, 0.6)
                font.family: backend.monoFamily
                font.pixelSize: 11
                Layout.minimumWidth: 40
                horizontalAlignment: Text.AlignRight
            }

            AppButton {
                variant: "onDark"
                iconName: root.muted || root.volume === 0 ? "mute" : "volume"
                text: ""
                iconSize: 15
                horizPad: 5
                implicitHeight: 26
                radius: 4
                onClicked: root.toggleMute()
            }

            SeekBar {
                Layout.preferredWidth: 62
                Layout.preferredHeight: 20
                value: root.volume
                fillColor: Theme.cream
                trackColor: Qt.rgba(1, 1, 1, 0.22)
                onSeek: (ratio) => root.setVolume(ratio)
            }
        }
    }

    MouseArea {
        anchors.fill: parent
        z: 100
        acceptedButtons: Qt.RightButton
        onPressed: (mouse) => {
            if (mouse.button === Qt.RightButton && root.info && root.info.path)
                root.contextMenuRequested(mouse.x, mouse.y)
        }
    }

    Timer {
        id: saveTimer
        interval: 260
        repeat: false
        onTriggered: root.scheduleSave()
    }
}
