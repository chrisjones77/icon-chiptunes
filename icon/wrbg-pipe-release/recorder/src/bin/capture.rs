use icon_core::{
    icon2::{rom_with_nvram, workstation_nvram, Icon2, Variant},
    session::Rig,
};
use std::{
    env, fs,
    io::{BufWriter, Write},
    process::{Command, Stdio},
};

fn ws(rig: &mut Rig) -> &mut icon_core::icon2::Board {
    &mut rig.lan.icon2[0].as_mut().unwrap().board
}
fn mode(rig: &mut Rig) -> u8 {
    ws(rig).ports.get(&0xf700).copied().unwrap_or(0) & 7
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let mut rig = Rig::new(&fs::read(&args[1]).unwrap(), 0).unwrap();
    rig.ram_kb = 1024;
    rig.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    rig.wait_login(0).unwrap();
    rig.login(0, "root", "superuser").unwrap();
    let node = Icon2::new(rom_with_nvram(workstation_nvram(24, 1, Variant::Video)));
    rig.lan.power_on_icon2(0, node);
    rig.idle(100.);
    for (cmd, wait) in [
        ("root\r", 2.),
        ("superuser\r", 4.),
        ("stty -edit -echo\r", 2.),
        ("/pipe/pipe /pipe/receipt\r", 0.),
    ] {
        ws(&mut rig).type_text(cmd);
        rig.idle(wait);
    }
    let deadline = rig.seconds() + 180.;
    while mode(&mut rig) != 5 {
        rig.step();
        if rig.seconds() > deadline {
            fs::write("build/failure.rgba", ws(&mut rig).render_rgba()).unwrap();
            panic!(
                "No guest graphics. Receipt: {:?}",
                rig.run(0, "cat /pipe/receipt")
            );
        }
    }
    let origin = rig.seconds();
    ws(&mut rig).audio_restart();
    let mut ff = Command::new("ffmpeg")
        .args([
            "-y",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgba",
            "-video_size",
            "640x240",
            "-framerate",
            "15",
            "-i",
            "-",
            "-vf",
            "scale=640:480:flags=neighbor",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "build/picture.mp4",
        ])
        .stdin(Stdio::piped())
        .spawn()
        .unwrap();
    let mut video = BufWriter::new(ff.stdin.take().unwrap());
    let mut audio = BufWriter::new(fs::File::create("build/speaker.f32").unwrap());
    let mut peak = 0f32;
    let mut samples = 0;
    let frames = 168 * 15;
    let mut dac_frames = 0;
    for frame in 0..frames {
        while rig.seconds() - origin < (frame + 1) as f64 / 15. {
            rig.step();
        }
        assert_eq!(mode(&mut rig), 5);
        let board = ws(&mut rig);
        let ctrl = board.ports.get(&0xf7e0).copied().unwrap_or(0);
        assert_eq!(ctrl & 0x10, 0, "Speaker bit active");
        if ctrl & 1 != 0 {
            assert_eq!(board.ports.get(&0xf7e2), Some(&19));
            assert_eq!(board.ports.get(&0xf7e4), Some(&79));
            dac_frames += 1;
        }
        for s in board.take_audio(22050) {
            peak = peak.max(s.abs());
            samples += 1;
            audio.write_all(&s.to_le_bytes()).unwrap();
        }
        video.write_all(&board.render_rgba()).unwrap();
    }
    drop(video);
    audio.flush().unwrap();
    assert!(ff.wait().unwrap().success());
    ws(&mut rig).type_text("q");
    rig.idle(5.);
    assert_eq!(mode(&mut rig), 0);
    fs::write("build/console.rgba", ws(&mut rig).render_rgba()).unwrap();
    let receipt = rig.run(0, "cat /pipe/receipt").unwrap();
    fs::write("build/receipt.txt", &receipt).unwrap();
    println!("{receipt}");
    assert!(
        receipt.contains("ticks=3304/3304 passes=1")
            && receipt.contains("alarms=1 joined=1 faults=0 control=0")
    );
    let score = fs::read("build/score").unwrap();
    let attacks = score.iter().enumerate().filter(|&(i, &n)| n != 0 && (i == 0 || score[i-1] != n)).count();
    assert!(receipt.contains(&format!("notes={attacks} underruns=0")));
    assert!(dac_frames > 2400);
    assert!(peak > 0.1 && (samples as f64 / 22050. - 168.).abs() < 0.05);
    ws(&mut rig).type_text("stty -edit -echo\r");
    rig.idle(2.);
    ws(&mut rig).type_text("/pipe/pipe /pipe/controls\r");
    let control_deadline = rig.seconds() + 180.;
    while mode(&mut rig) != 5 {
        assert!(rig.seconds() < control_deadline, "Control run failed to start");
        rig.step();
    }
    rig.idle(2.);
    assert_eq!(mode(&mut rig), 5);
    ws(&mut rig).trackball_raw(75, 0);
    for key in ["p", "p", "b", "]", "b", "r", "q"] {
        ws(&mut rig).type_text(key);
        rig.idle(1.);
    }
    rig.idle(5.);
    assert_eq!(mode(&mut rig), 0);
    let controls = rig.run(0, "cat /pipe/controls").unwrap();
    fs::write("build/controls.txt", &controls).unwrap();
    assert!(controls.contains("play=1/1 mute=2 seek=1 reset=1"));
    fs::write(
        "build/levels.txt",
        format!("peak={peak}\nsamples={samples}\nframes={frames}\ndac_frames={dac_frames}\n"),
    )
    .unwrap();
}
