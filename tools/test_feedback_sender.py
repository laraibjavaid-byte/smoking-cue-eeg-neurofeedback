"""Stand-in for MATLAB: sends a fake feedback value on the 'NFT_Feedback' LSL stream.
Use it to test the bell without the headset/MATLAB. Start this BEFORE the experiment.
  python test_feedback_sender.py            -> value 1.0 every 3 s, 0.0 otherwise
Stop with Ctrl+C."""
import time, pylsl
info = pylsl.StreamInfo('NFT_Feedback', 'Feedback', 1, 0, pylsl.cf_float32, 'nft_feedback_test')
out = pylsl.StreamOutlet(info)
print('Sending test feedback on NFT_Feedback (Ctrl+C to stop)...')
t0 = time.time(); last = 0
while True:
    now = time.time()
    if now - last >= 3.0:
        out.push_sample([1.0]); last = now; print('sent 1.0')
    else:
        out.push_sample([0.0])
    time.sleep(0.1)
