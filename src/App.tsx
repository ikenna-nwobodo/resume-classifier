import { useState } from "react";
import "./App.css";

function App() {
  const [resume, setResume] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setResume(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!resume) return;

    const formData = new FormData();
    formData.append("resume", resume);

    try {
      const response = await fetch("/api/classify", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const text = await response.text();
        console.error("Server returned error:", text);
        return;
      }

      const data = await response.json();
      setResult(data);
    } catch (err) {
      console.error("Upload error:", err);
    }
  };

  return (
    <>
      <h1>Resume classifier</h1>
      <div className="card bg-sky-700xb p-4 rounded-md">
        <input type="file" accept=".pdf" onChange={handleFileChange} />
        <button onClick={handleUpload}>Classify</button>
        {result && (
          <div>
            <p>Predicted Category: {result.category}</p>
            {typeof result.confidence === "number" && (
              <p>Confidence: {(result.confidence * 100).toFixed(1)}%</p>
            )}
            {Array.isArray(result.top_k) && result.top_k.length > 0 && (
              <div>
                <p>Top 3:</p>
                <ol>
                  {result.top_k.map((item: any, idx: number) => (
                    <li key={idx}>
                      {item.category} — {(item.confidence * 100).toFixed(1)}%
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </div>
        )}
      </div>
    </>
  );
}

export default App;
