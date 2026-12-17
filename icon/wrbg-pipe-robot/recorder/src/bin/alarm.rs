use icon_core::devices::tms5220::Tms5220;
use std::fs;
fn main() {
    let frames = fs::read("build/alarm.lpcframes").unwrap();
    let mut bits = Vec::new();
    let mut field = |value: u8, width| {
        for bit in (0..width).rev() {
            bits.push((value >> bit) & 1u8);
        }
    };
    for f in frames.chunks_exact(12) {
        field(f[0], 4);
        if f[0] == 0 || f[0] == 15 {
            continue;
        }
        field(0, 1);
        field(f[1], 6);
        for (j, width) in [5, 5, 4, 4, 4, 4, 4, 3, 3, 3]
            .iter()
            .enumerate()
            .take(if f[1] == 0 { 4 } else { 10 })
        {
            field(f[j + 2], *width);
        }
    }
    let stream: Vec<u8> = bits
        .chunks(8)
        .map(|b| b.iter().enumerate().fold(0, |n, (k, x)| n | (x << k)))
        .collect();
    let mut chip = Tms5220::default();
    chip.write(0x60);
    let mut at = 0;
    let mut pcm = Vec::new();
    for _ in 0..(frames.len() / 12 + 2) * 200 {
        if chip.read_status() & 0x40 != 0 {
            for &b in &stream[at..(at + 8).min(stream.len())] {
                chip.write(b);
                at += 1;
            }
        }
        pcm.extend_from_slice(&(chip.sample() / 2).to_le_bytes());
    }
    assert!(pcm.len() < 65000 && at == stream.len());
    fs::write(
        "build/alarm.h",
        format!("#define ALARM_BYTES {}U\n", pcm.len()),
    )
    .unwrap();
    fs::write("build/alarm", pcm).unwrap();
}
