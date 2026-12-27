use icon_core::cpu::CpuBus;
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
fn ws(r: &mut Rig, k: usize) -> &mut Board {
    &mut r.lan.icon2[k].as_mut().unwrap().board
}
fn idle(r: &mut Rig, t: f64) {
    r.lan.run((CPU_HZ as f64 * t) as u64);
}
#[path = "../prelude.rs"]
mod prelude;
#[allow(dead_code)]
#[path = "../prompts.rs"]
mod prompts;
fn missing_node(r: &mut Rig) -> Option<u8> {
    for (k, &node) in IDS.iter().enumerate() {
        if !ready(r, k) {
            return Some(node);
        }
    }
    for j in 1..=4 {
        if r.machine_mut(j).unwrap().board.io_read8(0xf983) & 4 != 0 {
            return Some(27 + j as u8);
        }
    }
    None
}

// Check at t=0 and once more after the final simulated second.
fn wait_for_band<T>(
    state: &mut T,
    mut missing: impl FnMut(&mut T) -> Option<u8>,
    mut tick: impl FnMut(&mut T),
) -> Result<(), u8> {
    for _ in 0..60 {
        if missing(state).is_none() {
            return Ok(());
        }
        tick(state);
    }
    match missing(state) {
        Some(node) => Err(node),
        None => Ok(()),
    }
}

fn main() {
    let title = env::var_os("PIPE_MARQUEE").is_some();
    let args: Vec<_> = env::args().collect();
    let mut r = Rig::new(&fs::read(&args[1]).unwrap(), 4).unwrap();
    r.ram_kb = 1024;
    r.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    r.wait_login(0).unwrap();
    if title {
        prelude::still(&mut r, 27, "login");
    }
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    r.login(0, &user, &pass).unwrap();
    for k in 0..27 {
        for trial in 1..=3 {
            r.lan.power_on_icon2(
                k,
                Icon2::new(rom_with_nvram(workstation_nvram(IDS[k], 1, Variant::Video))),
            );
            for second in 0..45 {
                idle(&mut r, 1.);
                if title && second == 5 {
                    prelude::still(&mut r, k, "boot");
                }
                if prompts::ready(&mut r, k, prompts::LOGIN) {
                    break;
                }
            }
            if prompts::ready(&mut r, k, prompts::LOGIN) {
                break;
            }
            println!("boot retry {} {trial}", IDS[k]);
        }
        assert!(prompts::ready(&mut r, k, prompts::LOGIN));
        if title {
            prelude::still(&mut r, k, "login");
        }
        println!("ICON2 {} {}", IDS[k], r.seconds());
    }
    for (line, prompt, next) in [
        (user.as_str(), prompts::LOGIN, prompts::PASSWORD),
        (pass.as_str(), prompts::PASSWORD, prompts::SHELL),
        ("stty -edit", prompts::SHELL, prompts::SHELL),
    ] {
        prompts::wait(&mut r, 27, prompt);
        for k in 0..27 {
            ws(&mut r, k).type_text(&format!("{line}\r"));
            idle(&mut r, 0.5);
        }
        idle(&mut r, 3.);
        prompts::wait(&mut r, 27, next);
        println!("prompt {}", r.seconds());
    }
    for j in 1..=4 {
        let mut nv = r.boot_nvram(j);
        nv[10] = ((27 + j as u16) << 8) | 1;
        r.set_nvram(j, Some(nv)).unwrap();
        r.power_on_workstation(j).unwrap();
        assert!(r.machine(j).unwrap().board.speech.is_some());
        idle(&mut r, 5.);
        if title {
            prelude::still(&mut r, 27 + j, "boot");
        }
    }
    for j in 1..=4 {
        r.wait_login(j).unwrap();
        if title {
            prelude::still(&mut r, 27 + j, "login");
        }
        r.login(j, &user, &pass).unwrap();
        r.run(j, "stty -edit").unwrap();
        println!("ICON1 {} {}", 27 + j, r.seconds());
    }
    if title {
        return prelude::record(&mut r);
    }
    r.type_text(0, "/pipe/top\r").unwrap();
    idle(&mut r, 3.);
    for k in (12..27).rev().chain(0..12) {
        ws(&mut r, k).type_text(&format!("{}\r", command(k)));
        if k >= 12 || k == 0 {
            for _ in 0..30 {
                idle(&mut r, 1.);
                if ready(&mut r, k) {
                    break;
                }
            }
            assert!(ready(&mut r, k), "load {}", IDS[k]);
        } else {
            idle(&mut r, 1.);
        }
    }
    for j in 1..=4 {
        r.type_text(j, &format!("/pipe/sing /pipe/r{} {}\r", 27 + j, j - 1))
            .unwrap();
        idle(&mut r, 4.);
    }
    wait_for_band(&mut r, missing_node, |rig| idle(rig, 1.))
        .unwrap_or_else(|node| panic!("node {node} not ready after 60 seconds; capture cancelled"));
    println!("armed {}", r.seconds());
    let mut video = Command::new("ffmpeg")
        .args([
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "2560x960",
            "-r",
            "5",
            "-i",
            "-",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "14",
            "-g",
            "10",
            "-movflags",
            "+faststart",
            "wall.mp4",
        ])
        .stdin(Stdio::piped())
        .spawn()
        .unwrap();
    let mut pipe = video.stdin.take().unwrap();
    let mut audio: Vec<_> = (0..12)
        .map(|i| BufWriter::new(fs::File::create(format!("{i}.f32")).unwrap()))
        .collect();
    ws(&mut r, 0).type_text(" ");
    for j in 1..=4 {
        idle(&mut r, 0.25);
        r.type_text(j, " ").unwrap();
    }
    for k in 1..12 {
        idle(&mut r, 0.25);
        ws(&mut r, k).type_text(" ");
    }
    for j in 1..=4 {
        r.machine_mut(j).unwrap().board.audio_restart();
    }
    for k in 2..10 {
        ws(&mut r, k).audio_restart();
    }
    let start = r.seconds();
    let mut first = [0u64; 12];
    let mut last = [0u64; 12];
    for frame in 0..845 {
        let end = start + (frame + 1) as f64 / 5.;
        while r.seconds() < end {
            let cycles = ((end - r.seconds()) * CPU_HZ as f64).ceil() as u64;
            r.lan
                .run(cycles.clamp(1, if frame < 10 { 100 } else { 10000 }));
            for k in 0..12 {
                if ws(&mut r, k).ports.get(&0xf7e0).copied().unwrap_or(0) & 9 == 9 {
                    let us = ((r.seconds() - start) * 1e6).round() as u64;
                    if first[k] == 0 {
                        first[k] = us;
                    }
                    last[k] = us;
                }
            }
        }
        let mut rgb = vec![0; 2560 * 960 * 3];
        for (i, &slot) in SLOTS.iter().enumerate() {
            let data = if i < 27 {
                ws(&mut r, i).render_rgba()
            } else {
                r.machine(i - 27).unwrap().board.render_rgba()
            };
            assert_eq!(data.len(), 640 * 240 * 4);
            for (y, row) in data.chunks_exact(640 * 4).enumerate() {
                let off = ((slot / 8 * 240 + y) * 2560 + slot % 8 * 320) * 3;
                for (a, b) in rgb[off..off + 960]
                    .chunks_exact_mut(3)
                    .zip(row.chunks_exact(8))
                {
                    a.copy_from_slice(&b[..3]);
                }
            }
        }
        pipe.write_all(&rgb).unwrap();
        for (i, file) in audio.iter_mut().enumerate() {
            let x = if i < 4 {
                r.machine_mut(i + 1).unwrap().board.take_audio(22050)
            } else {
                ws(&mut r, i - 2).take_audio(22050)
            };
            for s in x {
                file.write_all(&s.to_le_bytes()).unwrap();
            }
        }
        if frame % 50 == 0 {
            println!("{}s {} packets {first:?}", frame / 5, r.lan.packets);
        }
        if frame == 40 && first.contains(&0) {
            break;
        }
    }
    drop(pipe);
    assert!(video.wait().unwrap().success());
    idle(&mut r, 10.);
    println!("end {last:?}");
    fs::write("results.img", r.hard_disk().unwrap()).unwrap();
    assert!(!first.contains(&0));
}
fn ready(r: &mut Rig, k: usize) -> bool {
    ws(r, k).ports.get(&0xf700).copied().unwrap_or(0) & 7 == 5
}
const IDS: [u8; 27] = [
    24, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43,
    44, 45, 46,
];
const SLOTS: [usize; 32] = [
    8, 16, 9, 17, 13, 21, 14, 22, 15, 23, 10, 11, 25, 26, 27, 28, 29, 0, 1, 5, 6, 7, 2, 4, 24, 30,
    31, 3, 12, 18, 19, 20,
];

fn command(k: usize) -> String {
    let (name, arg) = match k {
        0..=9 => ("band", k.to_string()),
        10..=11 => ("video", (k - 10).to_string()),
        _ => ("relay", format!("{}{}", (k - 12) % 5, (k - 12) / 5)),
    };
    format!("/pipe/{name} /pipe/r{} {arg}", IDS[k])
}

#[cfg(test)]
mod tests {
    use super::wait_for_band;

    #[test]
    fn stalled_station_blocks_capture() {
        for node in [24, 31] {
            let mut seconds = 0;
            let result = wait_for_band(&mut seconds, |_| Some(node), |t| *t += 1);
            assert_eq!(result, Err(node));
            assert_eq!(seconds, 60);
        }
    }

    #[test]
    fn readiness_includes_the_last_tick() {
        for deadline in [0, 1, 60] {
            let mut seconds = 0;
            let result =
                wait_for_band(&mut seconds, |t| (*t < deadline).then_some(28), |t| *t += 1);
            assert_eq!(result, Ok(()));
            assert_eq!(seconds, deadline);
        }
    }
}
