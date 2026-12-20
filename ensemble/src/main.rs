// Local recorder. One LEXICON, four independent network-booted ICON2 boards.
use icon_core::{
    icon2::{rom_with_nvram, workstation_nvram, Board, Icon2, Variant},
    machine::CPU_HZ,
    session::Rig,
};
use std::{
    env, fs,
    io::{BufWriter, Write},
    process::{Command, Stdio},
};
const N: usize = 4;
fn ws(r: &mut Rig, k: usize) -> &mut Board {
    &mut r.lan.icon2[k].as_mut().unwrap().board
}
fn port(r: &mut Rig, k: usize, p: u16) -> u8 {
    ws(r, k).ports.get(&p).copied().unwrap_or(0)
}
fn mode(r: &mut Rig, k: usize) -> u8 {
    port(r, k, 0xf700) & 7
}
fn idle(r: &mut Rig, t: f64) {
    r.lan.run((CPU_HZ as f64 * t) as u64);
}
fn broadcast(r: &mut Rig, s: &str) {
    for k in 0..N {
        ws(r, k).type_text(s);
    }
}
fn show(r: &mut Rig) {
    for k in 0..N {
        if mode(r, k) != 5 {
            println!(
                "{} {:?}",
                k + 24,
                ws(r, k)
                    .screen_text()
                    .trim()
                    .lines()
                    .rev()
                    .take(4)
                    .collect::<Vec<_>>()
            );
        }
    }
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let mut r = Rig::new(&fs::read(&args[1]).unwrap(), 0).unwrap();
    r.ram_kb = 1024;
    let probe = env::var_os("PROBE").is_some();
    let out = if probe { "build/probe" } else { "build/arcnet" };
    fs::create_dir_all(out).unwrap();
    r.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    r.wait_login(0).unwrap();
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    r.login(0, &user, &pass).unwrap();
    println!("LEXICON ready");
    for k in 0..N {
        r.lan.power_on_icon2(
            k,
            Icon2::new(rom_with_nvram(workstation_nvram(
                24 + k as u8,
                1,
                Variant::Video,
            ))),
        );
        idle(&mut r, 3.);
    }
    for i in 0..15 {
        idle(&mut r, 10.);
        println!("boot {}", i * 10 + 10);
        if (0..N).all(|k| ws(&mut r, k).screen_text().contains("Login:")) {
            break;
        }
    }
    show(&mut r);
    for (cmd, t) in [
        (&user, 4.),
        (&pass, 8.),
        (&String::from("stty -edit -echo"), 3.),
    ] {
        broadcast(&mut r, &format!("{cmd}\r"));
        idle(&mut r, t);
    }
    for k in 0..N {
        ws(&mut r, k).type_text(&format!("/pipe/pipe /pipe/r{} {}\r", 24 + k, k));
        idle(&mut r, 1.);
    }
    for _ in 0..40 {
        idle(&mut r, 4.);
        let modes: Vec<_> = (0..N).map(|k| mode(&mut r, k)).collect();
        println!("arm {modes:?}");
        if modes == [5; N] {
            break;
        }
    }
    show(&mut r);
    assert!((0..N).all(|k| mode(&mut r, k) == 5));
    idle(&mut r, 3.);
    let mut ff = Command::new("ffmpeg")
        .args([
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgba",
            "-video_size",
            "1280x480",
            "-framerate",
            "15",
            "-i",
            "-",
            "-vf",
            "scale=1280:960:flags=neighbor",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            &format!("{out}/wall.mp4"),
        ])
        .stdin(Stdio::piped())
        .spawn()
        .unwrap();
    let mut video = BufWriter::new(ff.stdin.take().unwrap());
    let mut stems: Vec<_> = (0..N)
        .map(|k| BufWriter::new(fs::File::create(format!("{out}/{}.f32", 24 + k)).unwrap()))
        .collect();
    for k in 0..N {
        assert_eq!(port(&mut r, k, 0xf7e0) & 1, 0);
        ws(&mut r, k).audio_restart();
    }
    let mut first = [0; N];
    let mut last = [0; N];
    let start = r.seconds();
    // Only the bandleader receives a key. All other starts are guest IPC.
    ws(&mut r, 0).type_text(" ");
    for frame in 0..if probe { 15 * 4 } else { 168 * 15 } {
        let end = start + (frame + 1) as f64 / 15.;
        while r.seconds() < end {
            let remain = ((end - r.seconds()) * CPU_HZ as f64).ceil() as u64;
            r.lan.run(remain.clamp(
                1,
                if frame < 30 || frame > 2460 {
                    100
                } else {
                    CPU_HZ as u64 / 500
                },
            ));
            for k in 0..N {
                let ctrl = port(&mut r, k, 0xf7e0);
                if ctrl & 9 == 9 {
                    assert_eq!(ctrl & 16, 0);
                    let us = ((r.seconds() - start) * 1000000.).round() as u64;
                    if first[k] == 0 {
                        first[k] = us;
                    }
                    last[k] = us;
                }
            }
        }
        let mut screens = vec![];
        for k in 0..N {
            assert_eq!(mode(&mut r, k), 5);
            let board = ws(&mut r, k);
            for s in board.take_audio(22050) {
                stems[k].write_all(&s.to_le_bytes()).unwrap();
            }
            screens.push(board.render_rgba());
        }
        for row in [0, 2] {
            for y in 0..240 {
                for k in row..row + 2 {
                    video
                        .write_all(&screens[k][y * 2560..(y + 1) * 2560])
                        .unwrap();
                }
            }
        }
        if frame % 225 == 0 {
            println!("score {} s, DAC onset {first:?}", frame / 15);
        }
    }
    drop(stems);
    drop(video);
    assert!(ff.wait().unwrap().success());
    println!("DAC us start {first:?} last {last:?}");
    broadcast(&mut r, "q");
    idle(&mut r, 8.);
    let mut report = format!("DAC us start {first:?} last {last:?}\n");
    for k in 0..N {
        let s = r.run(0, &format!("cat /pipe/r{}", k + 24)).unwrap();
        println!("node {} {s}", k + 24);
        report.push_str(&format!("node {} {s}\n", 24 + k));
    }
    fs::write(format!("{out}/receipt.txt"), &report).unwrap();
    assert!(first.iter().all(|t| *t > 0));
    assert_eq!(report.matches("BAND probes=18 ").count(), 1);
    assert_eq!(report.matches("BAND probes=6 ").count(), 3);
    assert_eq!(report.matches("error=0").count(), N);
    if probe {
        return;
    }
    for expected in [
        "ticks=3304/3304 passes=1",
        "underruns=0",
        "joined=1 faults=0 control=0",
    ] {
        assert_eq!(report.matches(expected).count(), N);
    }
}
