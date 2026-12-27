package test.ytcar.focus;
import android.app.Activity;
import android.os.Bundle;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.util.Log;
import java.lang.reflect.Proxy;

// Disposable test Activity, with the exact editor bytecode from the build.
// Only the Android Auto host is simulated.
public final class FocusProbe extends Activity {
  EditText box;
  int calls,step;
  boolean active,owner,invalid;
  String[] cases={"success","dropped","wrongOwner","focusDenied","cancel","hidden","limit","alreadyActive"};
  int[] expected={1,2,1,1,0,0,2,0};
  public void onCreate(Bundle b) {
    super.onCreate(b);
    try {
      box=(EditText)Class.forName("com.otonoj1301.ytcar.car.CarTextInput")
          .getConstructor(android.content.Context.class).newInstance(this);
      FrameLayout root=new FrameLayout(this);
      root.setFocusableInTouchMode(true);
      box.setAlpha(0);
      box.setShowSoftInputOnFocus(false);
      root.addView(box,new FrameLayout.LayoutParams(2,2));
      setContentView(root);
      box.postDelayed(this::next,400);
    } catch(Exception ex) {throw new RuntimeException(ex);}
  }
  void next(){
    try {
      if(step==cases.length){Log.i("FocusProbe","ALL PASS");finish();return;}
      String mode=cases[step];
      calls=0;invalid=false;
      active=mode.equals("wrongOwner") || mode.equals("alreadyActive");
      owner=mode.equals("alreadyActive");
      box.setVisibility(0);
      box.setFocusableInTouchMode(true);
      if(active)box.requestFocus();
      if(mode.equals("focusDenied"))box.setFocusable(false);
      Class<?> im=Class.forName("com.google.android.gms.car.input.InputManager");
      Object manager=Proxy.newProxyInstance(getClassLoader(),new Class[]{im},(obj,m,args)->{
        switch(m.getName()){
          case "isValid":return true;
          case "isInputActive":return active;
          case "isCurrentCarEditable":return owner && args[0]==box;
          case "startInput":
            if(!box.isFocused() || args[0]!=box)invalid=true;
            calls++;
            owner=active=!mode.equals("limit") && (!mode.equals("dropped") || calls==2);
            return null;
          default:throw new AssertionError(m.getName());
        }
      });
      box.getClass().getMethod("queueSearchInput",im).invoke(box,manager);
      if(mode.equals("cancel"))box.getClass().getMethod("cancelPendingInput").invoke(box);
      if(mode.equals("hidden"))box.setVisibility(8);
      if(mode.equals("focusDenied"))box.postDelayed(()->box.setFocusableInTouchMode(true),150);
      box.postDelayed(()->{
        if(invalid || calls!=expected[step])throw new AssertionError(mode+" calls="+calls);
        Log.i("FocusProbe","PASS "+mode+" calls="+calls);
        step++;
        next();
      },650);
    } catch(Exception ex) {throw new RuntimeException(ex);}
  }
}
