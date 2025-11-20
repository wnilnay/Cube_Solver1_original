import pigpio
import time
from enum import Enum
import threading as t
from Config_Angle import Outside_Angle

class Servo_Position(Enum):
    U_Outside = 0
    U_Inside  = 1
    D_Outside = 2
    D_Inside  = 3
    L_Outside = 4
    L_Inside  = 5
    R_Outside = 6
    R_Inside  = 7

class Servo_Angle(Enum):
    U_Outside_Middle = 180#特別
    U_Outside_Go = int(Outside_Angle["Top"]) 
    U_Outside_Back = 180

    D_Outside_Middle = 165
    D_Outside_Go = int(Outside_Angle["Bottom"])  #55有點緊?
    D_Outside_Back = 180

    L_Outside_Middle = 100
    L_Outside_Go = int(Outside_Angle["Left"]) 
    L_Outside_Back = 180

    R_Outside_Middle = 130
    R_Outside_Go = int(Outside_Angle["Right"]) 
    R_Outside_Back = 180

    U_Inside_CW = 0
    U_Inside_Middle = 90
    U_Inside_CCW = 180

    D_Insdie_CW = 0
    D_Inside_Middle = 90
    D_Insdie_CCW = 180

    R_Inside_CW = 0
    R_Inside_Middle = 85
    R_Inside_CCW = 180

    L_Inside_CW = 0
    L_Inside_Middle = 90
    L_Inside_CCW = 180


class Servo_Controller:
  def __init__(self,pi,calibration_data,servo_pins):
    self.pi = pi
    self.servo_pins = servo_pins
    self.current_angles = {pin: None for pin in self.servo_pins}
    self.calibration_data = calibration_data
    

  def set_servo_angle(self, gpio_pin, angle, check_current=True,NoDelay = False):
    #global current_angles

    # if don't need to check angle , move directly
    if not check_current or self.current_angles[gpio_pin] != angle:
        # let the angle between 0° and 180°
        angle = max(0, min(180, angle))

        # read each servo's pulse_width's ranges
        min_pulse_width = self.calibration_data[gpio_pin]["min"]
        max_pulse_width = self.calibration_data[gpio_pin]["max"]

        # calculate the pulse_width
        pulse_width = min_pulse_width + (angle / 180.0) * (max_pulse_width - min_pulse_width)

        # set the servo's PWM pulse_width
        self.pi.set_servo_pulsewidth(gpio_pin, pulse_width)

        # update current angle
        self.current_angles[gpio_pin] = angle
        #print(str(gpio_pin) + "'s angle:" + str(current_angles[gpio_pin]))
        print(f"{gpio_pin} 移動到角度 {angle}°, 脈寬: {pulse_width}µs")
        if(NoDelay == False):
            time.sleep(0.5)
    else:
        print(f"{gpio_pin} 省略了一次動作,角度{angle}°、脈寬: µs")


  def Turn_Right(self,n,d):
    right_i_degree_out = 180
    right_i_degree_in = 0
    
    if(d == -1):
      right_i_degree_out = 0
      right_i_degree_in = 180
        
    if(n == 2):
      self.set_servo_angle(self.servo_pins[6], 180)
      self.set_servo_angle(self.servo_pins[7], right_i_degree_in)
      self.set_servo_angle( self.servo_pins[6], 0)
        
    self.set_servo_angle( self.servo_pins[7], right_i_degree_out,True,True)
    time.sleep(0.4)
    if(n == 2):
      time.sleep(0.4)
    self.R_W()
    time.sleep(0.2)
  def Turn_Left(self,n,d):
      left_i_degree_out = 180
      left_i_degree_in = 0
      
      
      if(d == -1):
          left_i_degree_out = 0
          left_i_degree_in = 180
          
      if(n == 2):
          self.set_servo_angle( self.servo_pins[4], 180)
          self.set_servo_angle( self.servo_pins[5], left_i_degree_in)
          self.set_servo_angle( self.servo_pins[4], 10)
      
      self.set_servo_angle( self.servo_pins[5], left_i_degree_out,True,True)
      time.sleep(0.4)
      if(n == 2):
          time.sleep(0.4)
      self.L_W()   
  def Turn_Down(self,n,d):
      down_i_degree_out = 180
      down_i_degree_middle = 90
      down_i_degree_in = 0
      
      if(d == -1):
          down_i_degree_out = 0
          down_i_degree_in = 180
          
      if(n == 2):
          self.set_servo_angle( self.servo_pins[2], 180)
          self.set_servo_angle( self.servo_pins[3], down_i_degree_in)
          self.set_servo_angle( self.servo_pins[2], Servo_Angle.D_Outside_Go.value)
          
      #L_R_Go()
      
      self.set_servo_angle( self.servo_pins[3], down_i_degree_out)
      time.sleep(0.2)
      self.D_W()   
  def Turn_Top(self,n , d):
      d1 = 0
      d2 = 180
      
      if(d == -1):
          d1 = 180
          d2 = 0
          
      if(n == 2):
          self.set_servo_angle( self.servo_pins[0], 180)
          self.set_servo_angle( self.servo_pins[1], d1)
          self.set_servo_angle( self.servo_pins[0], 0)
      self.set_servo_angle(self.servo_pins[0],Servo_Angle.U_Outside_Go.value+10)
      self.set_servo_angle( self.servo_pins[1], d2)
      time.sleep(0.5)
      self.U_W()
  def Turn_Back(self,n , d):
      self.L_R_Back()
      self.set_servo_angle( self.servo_pins[1], 180,True,True)
      self.set_servo_angle( self.servo_pins[3], 0,True,True)
      
      time.sleep(0.5)
      self.L_R_Go()
      self.U_D_W()
      
      self.Turn_Right(n,d)
      
      self.set_servo_angle( self.servo_pins[0], 180,True,True)
      #time.sleep(0.5)
      self.L_R_Back()
      
      self.set_servo_angle( self.servo_pins[1], 0,True,True)
      self.set_servo_angle( self.servo_pins[3], 180,True,True)
      
      time.sleep(0.15)
      self.L_R_Go()
      
      self.U_D_W()        
  def Turn_Front(self,n , d):
      # let outside Back
      
      self.L_R_Back()
      self.set_servo_angle( self.servo_pins[1], 180,True,True)
      #time.sleep(0.1)
      self.set_servo_angle( self.servo_pins[3], 0,True,True)

      time.sleep(0.5)
      self.L_R_Go()
      self.U_D_W()
      
      self.Turn_Left(n,d)
      time.sleep(0.1)

      
      self.set_servo_angle( self.servo_pins[0], 0,True,True)
      self.L_R_Back()

      #time.sleep(0.2)
      self.set_servo_angle( self.servo_pins[1], 0,True,True)
      #time.sleep(0.07)
      self.set_servo_angle( self.servo_pins[3], 180,True,True)
    
      time.sleep(0.15)
      self.L_R_Go()
      #time.sleep(0.2)
      self.U_D_W()


  def R_W(self):
    # let the Right side's servo init
    '''
    1. let the outside back half
    2. let the inside middle
    3. let the outside go
    '''
    self.set_servo_angle( self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Middle.value)
    self.set_servo_angle( self.servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value)
    self.set_servo_angle( self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value)
    time.sleep(0.1)
  def L_W(self):
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value)
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Inside.value], Servo_Angle.L_Inside_Middle.value)
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value)
      time.sleep(0.1)
  def U_W(self):
      #                                   150
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Middle.value)
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_Middle.value)
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value)
      time.sleep(0.1)
  def D_W(self):
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Middle.value)
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value)
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value)
      time.sleep(0.1)   
  def L_R_W(self):
      # let left and right sides' servo init in the same time
      # will wait them finish
      def t1_1():
          self.L_W()
      def t1_2():
          self.R_W()
              
      self.U_D_Go()
      t11 = t.Thread(target = t1_1)
      t12 = t.Thread(target = t1_2)
      
      t11.start()
      t12.start()
      t11.join()
      t12.join()   
  def U_D_W(self):
    # let Up and down sides' servo init in the same time
    # will wait them finish
    def t1_1():
      self.U_W()
    def t1_2():
      self.D_W()
            
    self.L_R_Go()
    t11 = t.Thread(target = t1_1)
    t12 = t.Thread(target = t1_2)
    t12.start()
    time.sleep(0.5)
    t11.start()
    
    t11.join()
    t12.join()   


  def All_Motor_Init(self,x:bool):
      '''
      let the motor's inside turn to middle and let the motor's outside turn back
      param
          x:
              true  -> motor's outside go out
              false -> motor's outside just back
      '''

      def t1_1():
        # let all outside motor back
        self.All_Outside_Back()

      def t1_2():
        #let all inside motor turn to middle
        self.All_Inside_Middle()
      
      t11 = t.Thread(target = t1_1)
      t12 = t.Thread(target = t1_2)
      
      # Asynchronous
      t11.start()
      t12.start()

      # wait all thread complete
      t11.join()
      t12.join()
      
      #let all outside motor to middle
      if(x == True):
          self.All_Outside_Go()
  def All_Outside_Back(self):
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Back.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Back.value,True,True)
      time.sleep(0.2)    
  def All_Outside_Go(self):
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value,True,True)  
  def All_Inside_Middle(self):
      for i in range(1,8,2):
          if(i==3):
              self.set_servo_angle( self.servo_pins[i], Servo_Angle.D_Inside_Middle.value,True,True)
              time.sleep(0.1)
              continue
          if(i==7):
              self.set_servo_angle( self.servo_pins[i],Servo_Angle.R_Inside_Middle.value,True,True)
              time.sleep(0.1)
              continue
          self.set_servo_angle( self.servo_pins[i], 90,True,True)
          time.sleep(0.1)
      time.sleep(0.5)


  def L_R_Middle(self):
      # let left and right 's inside turn to middle
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Inside.value], Servo_Angle.L_Inside_Middle.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.R_Inside.value], Servo_Angle.R_Inside_Middle.value,True,True)
      time.sleep(0.5)
  def U_D_Middle(self):
      # let Top and down 's inside turn to middle
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Inside_Middle.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Inside.value], Servo_Angle.U_Inside_Middle.value,True,True)
      time.sleep(0.5)
  def L_R_Go(self):
      # let left and right 's outside Go
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Go.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Go.value,True,True)
      time.sleep(0.2)
  def L_R_Back(self):
      # let left and right 's outside Back
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Back.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Back.value,True,True)

      for i in range(4,7,2):
          self.set_servo_angle( self.servo_pins[i], 180,True,True)
          time.sleep(0.1)
      time.sleep(0.2) 
  def U_D_Go(self):
      # let top and down 's outside Go
      self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Go.value,True,True)
      #time.sleep(0.2)
  def U_D_Back(self):
    # let top and down 's outside Back
    self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Back.value,True,True)
    time.sleep(0.2)


  def X(self,n:int,d = 1):
      '''
      param
      n=> 1:90 / 2:180
      d=> 1:正轉 / 2: 反轉
      '''
      rd1 = 0
      rd2 = 180
      ld1 = 180
      ld2 = 0

      if(d == -1):
          rd1 = 180
          rd2 = 0
          ld1 = 0
          ld2 = 180

      if(n ==2):
          self.U_D_Go()
          self.L_R_Back()
          self.set_servo_angle( self.servo_pins[Servo_Position.L_Inside.value], ld1 , True ,True)
          self.set_servo_angle( self.servo_pins[Servo_Position.R_Inside.value], rd1 , True ,True)
          time.sleep(0.1)
          
      self.L_R_Go()
      time.sleep(0.4)
      self.U_D_Back()
          
      self.U_D_Middle()
      self.set_servo_angle( self.servo_pins[Servo_Position.L_Inside.value], ld2 , True ,True)
      self.set_servo_angle( self.servo_pins[Servo_Position.R_Inside.value], rd2,True,True)

      time.sleep(0.6)
      if(n == 2):
          time.sleep(0.5)
      #set_angle_inside(180, part_right_i)
      self.U_D_Go()
      time.sleep(0.7)
      self.L_R_W()     
  def Y(self,n,d=1):
        ud1 = 180
        ud2 = 0
        dd1 = 0
        dd2 = 180

        if(d == -1):
            ud1 = 0
            ud2 = 180
            dd1 = 180
            dd2 = 0
        
        if(n ==2):
            self.L_R_Go()
            self.U_D_Back()
            self.set_servo_angle( self.servo_pins[Servo_Position.U_Inside.value], ud1 , True ,True)
            self.set_servo_angle( self.servo_pins[Servo_Position.D_Inside.value], dd1,True,True)
            time.sleep(0.6)
            
            
        self.U_D_Go()
        time.sleep(0.6)
        self.L_R_Back()
            
        self.L_R_Middle()
        self.set_servo_angle( self.servo_pins[1], ud2 , True ,True)
        self.set_servo_angle( self.servo_pins[3], dd2 , True ,True)

        time.sleep(0.5)
        if(n == 2):
            time.sleep(0.5)
        #set_angle_inside(180, part_right_i)
        self.L_R_Go()
        time.sleep(0.5)
        self.U_D_W()
    
    
  def Test_Inside(self):
      # test all motor inside 
      # let 0 -> 90 -> 180 -> 90
      for i in range(1,8,2):
          self.set_servo_angle( self.servo_pins[i], 0,True,True)
          time.sleep(0.5)
          self.set_servo_angle( self.servo_pins[i], 90,True,True)
          time.sleep(0.5)
          self.set_servo_angle( self.servo_pins[i], 180,True,True)
          time.sleep(0.5)
          self.set_servo_angle( self.servo_pins[i], 90,True,True)
          time.sleep(0.5)
  def Test_Outside(self):
      # test all motor outside 
      # let 0 -> 90 -> 180 -> 0
      for i in range(0,8,2):
          self.set_servo_angle( self.servo_pins[i], 0,True,True)
          time.sleep(0.5)
          self.set_servo_angle( self.servo_pins[i], 90,True,True)
          time.sleep(0.5)
          self.set_servo_angle( self.servo_pins[i], 180,True,True)
          time.sleep(0.5)
          self.set_servo_angle( self.servo_pins[i], 180,True,True)
          time.sleep(0.5)
  def Test_Inside_Servo(self,p:Servo_Position):
      for i in range(0,181,10):
          self.set_servo_angle(self.servo_pins[p.value],i)
  def Pause_Servo(self):
    for pin in self.servo_pins:
        self.pi.set_servo_pulsewidth(pin, 0)
  def U_fixed(self):
    self.set_servo_angle(self.servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Go.value)
    self.Pause_Servo()
    a = input()
    self.set_servo_angle(self.servo_pins[Servo_Position.U_Outside.value],Servo_Angle.U_Outside_Back.value)


  def wait_color(self):
    self.L_R_Go()
    time.sleep(0.1)
    self.set_servo_angle( self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Middle.value,True,True)
    self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Back.value,True,True)
    time.sleep(0.4)
    self.set_servo_angle( self.servo_pins[Servo_Position.D_Inside.value], Servo_Angle.D_Insdie_CW.value,True,True)
    time.sleep(0.4)
    self.set_servo_angle( self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Go.value,True,True)
    time.sleep(0.5)
    self.L_R_Back()

  def LongTimeSet(self):
    self.set_servo_angle(self.servo_pins[Servo_Position.D_Outside.value], Servo_Angle.D_Outside_Middle.value,True,True)
    self.set_servo_angle(self.servo_pins[Servo_Position.U_Outside.value], Servo_Angle.U_Outside_Middle.value,True,True)
    self.set_servo_angle(self.servo_pins[Servo_Position.L_Outside.value], Servo_Angle.L_Outside_Middle.value,True,True)
    self.set_servo_angle(self.servo_pins[Servo_Position.R_Outside.value], Servo_Angle.R_Outside_Middle.value,True,True)
    time.sleep(0.2) 
