from langchain_core.messages import HumanMessage, AIMessage
from src.layer3_swarm.tools.vision import VisionTools
from src.layer2_mcp.context import ctx
from typing import TypedDict, Dict, Any, List, Optional
import json
import os
import re
from datetime import datetime

# Definimos o contrato de dados que o Pyrefly vai vigiar
class VisionTrainingData(TypedDict):
    image_uri: str
    prediction: str
    confidence: float
    metadata: Dict[str, Any]

async def vision_node(state):
    """
    Vision Agent: Analyzes Images using VisionTools with RAG & Active Learning.
    """
    tools = VisionTools()
    messages = state.get("messages", [])
    
    # 1. Parsing Input - Extract file path from Ops response
    last_msg = messages[-1].content
    
    # Parse "OPS_FOUND: data/bronze/file.png" pattern
    # Parse "OPS_FOUND: data/bronze/file.png" pattern
    # Update: Include \s to support "WhatsApp Image 2026..."
    ops_found_match = re.search(r"OPS_FOUND:\s*(data/[\w/\.\-\s\(\)\[\]\+]+)", last_msg)
    
    if ops_found_match:
        image_uri = ops_found_match.group(1).strip()  # e.g., "data/bronze/gatito.jpg"
        print(f"   👁️ [VISION] Received path from Ops: {image_uri}")
    else:
        # Fallback: try to extract any path-like string
        path_match = re.search(r"(data/[\w/\.\-\s\(\)\[\]\+]+)", last_msg)
        if path_match:
            image_uri = path_match.group(1).strip()
            print(f"   👁️ [VISION] Extracted path: {image_uri}")
        else:
            # Fallback: use the actual image we have in bronze
            image_uri = "data/bronze/gatito.jpg"
            print(f"   ⚠️ [VISION] No path found in message, using fallback: {image_uri}")
    
    print(f"   👁️ [VISION] Analisando imagem: {image_uri}")

    # 2. RAG: Recall similar defects from Memory
    if ctx.memory_hub:
        past_defects = await ctx.memory_hub.recall(f"defect in {image_uri}", top_k=2)
        if past_defects:
            print(f"      🧠 [RAG] Recall: Found {len(past_defects)} similar past issues.")

    # 3. Execution: Run Vision Engine
    result = tools.analyze_image(image_uri)
    
    output_msg = "VISION_ERROR"
    
    if result["status"] == "SUCCESS":
        detections = result['data'].get('detections', [])
        status = result['data'].get('status', 'UNKNOWN')
        result_data = result.get('data', {})
        
        # 4. Save Metadata JSON to Silver & Ingest to Gold
        try:
            # Extract filename from path
            filename = os.path.basename(image_uri).split('.')[0]
            metadata_path = f"data/silver/{filename}_meta.json"
            
            # 4.1 Base metadata construction
            metadata = {
                "image_uri": image_uri,
                "analysis_timestamp": datetime.now().isoformat(),
                "status": status,
                "analyzed_by": "vision_agent"
            }
            
            # Add ALL fields from vision engine result
            for key, value in result_data.items():
                if key not in metadata:
                    metadata[key] = value
            
            # Ensure detections count
            metadata['detection_count'] = len(detections) if isinstance(detections, list) else 0
            
            # Ensure silver directory exists
            os.makedirs("data/silver", exist_ok=True)
            
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            print(f"      💾 [VISION] Metadata saved to {metadata_path}")
            
            # --- 4.2 Continuous Learning (Gold Layer Promotion) ---
            try:
                from src.layer1_core.pipelines.training_structurer import IngestionVerdict
                
                v_confidence = metadata.get("confidence", 0)
                v_suitability = metadata.get("suitability_score", 0.7)
                v_top_5 = metadata.get("top_5", [{"class": status, "confidence": v_confidence}])
                v_det_count = metadata.get("detection_count", 0)
                
                verdict = IngestionVerdict(
                    confidence=v_confidence,
                    suitability_score=v_suitability,
                    top_5=v_top_5,
                    detection_count=v_det_count
                )
                
                print(f"      ⚖️ [VERDICT] Status: {verdict.promotion_status} (Conf: {v_confidence:.2f}, Suit: {v_suitability}, Det: {v_det_count})")
                
                if verdict.promotion_status in ["GOLD", "SILVER"]:
                    target_zone = "automatic" if verdict.promotion_status == "GOLD" else "feedback"
                    
                    if ctx.structurer:
                         folder = ctx.structurer.promote_to_gold(
                             image_uri=image_uri,
                             silver_meta_path=metadata_path,
                             target_zone=target_zone
                         )
                         print(f"      🚀 [{verdict.promotion_status}] Sample promoted to {target_zone}: {os.path.basename(folder)}")

            except Exception as prom_e:
                print(f"      ⚠️ [GOLD] Verdict/Promotion Failed: {prom_e}")

            # 5. Log to Telemetry
            try:
                from src.layer5_telemetry.watcher import telemetry_watcher
                telemetry_watcher.log_analysis(
                    image_path=image_uri,
                    metadata_path=metadata_path,
                    status=status,
                    detections=len(detections)
                )
            except Exception as e:
                print(f"      ⚠️ [TELEMETRY] Failed to log: {e}")
            
            output_msg = f"Analysis Result: {status}. Detections: {len(detections)}. Metadata: {metadata_path}"
            
        except Exception as e:
            print(f"      ⚠️ [VISION] Metadata/Ingestion Flow Failed: {e}")
            output_msg = f"Analysis Result: {status}. Detections: {len(detections)} (metadata save failed)"
        
        # 5. Memory: Learn from this analysis
        if ctx.memory_hub:
            await ctx.memory_hub.remember(
                text=f"Analyzed {image_uri}. Result: {status}",
                metadata={"file": image_uri, "detections": len(detections)},
                outcome="success",
                source_type="vision_agent"
            )

    return {"messages": [AIMessage(content=output_msg)]}
