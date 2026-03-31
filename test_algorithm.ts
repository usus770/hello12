
const testText = `Furthermore, AI models are becoming significantly more comprehensive in their ability to utilize human data. Moreover, they indicate essential trends in technology. However, it is being observed that some models facilitate faster learning. In conclusion, it is essential to facilitate human-AI collaboration.`;

async function test() {
    console.log("Original Text:");
    console.log(testText);
    console.log("\n--- Sending to Humanize ---");
    
    const res = await fetch('http://localhost:3001/api/humanize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: testText })
    });
    const data = await res.json();
    console.log("\nHumanized Output:");
    console.log(data.humanized);
    
    console.log("\n--- Sending to Detect ---");
    const detectRes = await fetch('http://localhost:3001/api/detect', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: data.humanized })
    });
    const detectData = await detectRes.json();
    console.log("\nDetection Results:");
    console.log(JSON.stringify(detectData.results, null, 2));
}

test();
